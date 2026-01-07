  # === 配置你的 Azure 信息 ===
ENDPOINT = "https:// "
TRAINING_KEY = " xf"
PROJECT_ID = "0 "
import os
import json
import time
import requests
from azure.cognitiveservices.vision.customvision.training import CustomVisionTrainingClient
from azure.cognitiveservices.vision.customvision.training.models import ImageFileCreateEntry, Region, ImageFileCreateBatch
from msrest.authentication import ApiKeyCredentials

 

# Path configuration
BACKEND_DIR = "/Users/centianzhang/Documents/mac/StAndrews/imagine cup/web/backend"
REPORTS_DIR = os.path.join(BACKEND_DIR, "media/reports_data")

credentials = ApiKeyCredentials(in_headers={"Training-key": TRAINING_KEY})
trainer = CustomVisionTrainingClient(ENDPOINT, credentials)

def sync_data_to_custom_vision():
    print(f"Checking reports directory: {REPORTS_DIR}")
    
    try:
        # Step 0: Initial connection and tag synchronization
        tags = {tag.name: tag.id for tag in trainer.get_tags(PROJECT_ID)}
        print(f"Successfully connected. Current tags: {list(tags.keys())}")
    except Exception as e:
        print(f"Connection error: {e}")
        return

    # Step 1: Find and process JSON files
    json_files = [f for f in os.listdir(REPORTS_DIR) if f.endswith(".json")]
    if not json_files:
        print(f"No JSON files found in {REPORTS_DIR}. Skipping synchronization.")
        return

    for file_name in json_files:
        print(f"Processing report: {file_name}")
        file_path = os.path.join(REPORTS_DIR, file_name)
        
        with open(file_path, 'r') as f:
            try:
                data = json.load(f) #
            except json.JSONDecodeError:
                print(f"Error: Failed to parse {file_name}")
                continue

            results = data.get('results', []) #
            if not results:
                print(f"No objects found in {file_name}")
                continue

            # Step 2: Map regions to their respective image URLs
            image_map = {}
            for res in results:
                img_url = res['image_url'] #
                tag_name = res['object'] #
                
                # Create missing tags if not existing in Azure
                if tag_name not in tags:
                    print(f"Creating tag: {tag_name}")
                    new_tag = trainer.create_tag(PROJECT_ID, tag_name)
                    tags[tag_name] = new_tag.id
                    time.sleep(1) # Protect F0 tier limits
                
                # Define bounding box region
                region = Region(
                    tag_id=tags[tag_name],
                    left=float(res['x']),   #
                    top=float(res['y']),    #
                    width=float(res['w']),  #
                    height=float(res['h'])  #
                )
                
                if img_url not in image_map:
                    image_map[img_url] = []
                image_map[img_url].append(region)

            # Step 3: Prepare batch upload for each image
            image_entries = []
            for img_url, regions in image_map.items():
                # Extract local path from URL (e.g., http://127.0.0.1:8000/media/...)
                path_relative = img_url.split("8000/")[-1] 
                local_img_path = os.path.join(BACKEND_DIR, path_relative)

                if os.path.exists(local_img_path):
                    with open(local_img_path, "rb") as img_file:
                        file_base_name = os.path.basename(local_img_path)
                        # CRITICAL: This log confirms regions are being attached
                        print(f"Adding image: {file_base_name} with {len(regions)} boxes") 
                        
                        entry = ImageFileCreateEntry(
                            name=file_base_name,
                            contents=img_file.read(),
                            regions=regions # List of all detected boxes for this image
                        )
                        image_entries.append(entry)
                else:
                    print(f"Warning: Local image not found: {local_img_path}")

                # Batch upload every 10 entries
                if len(image_entries) >= 10:
                    batch = ImageFileCreateBatch(images=image_entries)
                    trainer.create_images_from_files(PROJECT_ID, batch=batch)
                    print("Uploaded batch of 10 images.")
                    image_entries = []
                    time.sleep(1)

            # Upload remaining images
            if image_entries:
                batch = ImageFileCreateBatch(images=image_entries)
                trainer.create_images_from_files(PROJECT_ID, batch=batch)
                print(f"Sync completed for {file_name}")

if __name__ == "__main__":
    sync_data_to_custom_vision()
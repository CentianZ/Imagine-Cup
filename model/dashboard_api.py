from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
# 👈 关键点：直接从你的 trainer 脚本导入已配置的实例
from trainer import trainer, PROJECT_ID 

app = FastAPI()

# 允许你的前端网页跨域访问数据
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/model/performance")
async def get_performance():
    try:
        # 1. 从 Azure 获取所有训练版本（Iterations）
        iterations = trainer.get_iterations(PROJECT_ID)
        performance_history = []
        
        for iter in iterations:
            # 2. 只有状态为 'Completed' 的版本才有统计指标
            if iter.status == "Completed":
                try:
                    # 获取该版本的详细指标：Precision, Recall, mAP
                    perf = trainer.get_iteration_performance(PROJECT_ID, iter.id)
                    performance_history.append({
                        "iteration": iter.name,
                        "precision": round(perf.precision * 100, 2), # 转为百分比
                        "recall": round(perf.recall * 100, 2),
                        "mAP": round(perf.average_precision * 100, 2),
                        "created": iter.created.strftime("%Y-%m-%d")
                    })
                except Exception:
                    # 跳过没有性能数据的无效版本
                    continue
        
        # 3. 返回按时间排序的数据供前端绘图
        return sorted(performance_history, key=lambda x: x['created'])
    
    except Exception as e:
        return {"error": "无法读取 Azure 数据", "details": str(e)}

if __name__ == "__main__":
    # 启动在 8001 端口，避免与 8000 后端冲突
    uvicorn.run(app, host="0.0.0.0", port=8001)
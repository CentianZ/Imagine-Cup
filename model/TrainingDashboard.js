"use client";
import { Box, Heading, SimpleGrid, Stat, StatLabel, StatNumber, VStack, Spinner } from '@chakra-ui/react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { useState, useEffect } from 'react';

export default function TrainingDashboard() {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('http://127.0.0.1:8001/api/model/performance')
      .then(res => res.json())
      .then(json => {
        setData(json);
        setLoading(false);
      });
  }, []);

  if (loading) return <Spinner color="cyan.400" size="xl" />;

  const latest = data[data.length - 1] || {};

  return (
    <Box p={8} bg="gray.950" minH="100vh">
      <VStack align="stretch" gap={8}>
        <Heading color="white">Model Training Dashboard</Heading>

        {/* 顶部核心指标 */}
        <SimpleGrid columns={{ base: 1, md: 3 }} gap={6}>
          <MetricCard label="mAP" value={`${latest.mAP || 0}%`} color="cyan.400" />
          <MetricCard label="Precision" value={`${latest.precision || 0}%`} color="yellow.400" />
          <MetricCard label="Recall" value={`${latest.recall || 0}%`} color="purple.400" />
        </SimpleGrid>

        {/* 训练趋势图 */}
        <Box bg="gray.900" p={6} borderRadius="3xl" height="500px">
          <Heading size="md" color="gray.400" mb={6}>Training Iterations Trend</Heading>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" />
              <XAxis dataKey="iteration" stroke="#718096" />
              <YAxis stroke="#718096" />
              <Tooltip contentStyle={{ backgroundColor: '#1A202C', borderColor: '#2D3748' }} />
              <Legend />
              <Line type="monotone" dataKey="mAP" stroke="#22D3EE" strokeWidth={3} dot={{ r: 6 }} />
              <Line type="monotone" dataKey="precision" stroke="#ECC94B" strokeWidth={2} />
              <Line type="monotone" dataKey="recall" stroke="#9F7AEA" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </Box>
      </VStack>
    </Box>
  );
}

function MetricCard({ label, value, color }) {
  return (
    <Box bg="gray.900" p={6} borderRadius="3xl" border="1px solid" borderColor="whiteAlpha.100">
      <Stat>
        <StatLabel color="gray.500" fontSize="sm">{label}</StatLabel>
        <StatNumber color={color} fontSize="4xl" fontWeight="black">{value}</StatNumber>
      </Stat>
    </Box>
  );
}

import React, { useState } from "react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Legend,
  BarChart,
  Bar,
} from "recharts";
import { motion } from "framer-motion";
import logo from "./logo new 2.png";   // ✅ Your updated logo
import background from "./energy.webp"; // ✅ Solar background

export default function Dashboard() {
  const [dateRange, setDateRange] = useState("This Week");

  const tasks = [
    { name: "Solar Installation", progress: 80, team: "Engineering", region: "South", status: "In Progress" },
    { name: "Battery Storage", progress: 50, team: "Operations", region: "North", status: "Pending" },
    { name: "Grid Connection", progress: 100, team: "Engineering", region: "East", status: "Completed" },
    { name: "Client Onboarding", progress: 60, team: "Sales", region: "West", status: "In Progress" },
  ];

  const taskStatusData = [
    { name: "Completed", value: 1 },
    { name: "In Progress", value: 2 },
    { name: "Pending", value: 1 },
  ];

  const weeklyProgressData = [
    { week: "Week 1", progress: 20 },
    { week: "Week 2", progress: 45 },
    { week: "Week 3", progress: 65 },
    { week: "Week 4", progress: 80 },
  ];

  const burndownData = [
    { day: "Mon", planned: 100, actual: 100 },
    { day: "Tue", planned: 80, actual: 85 },
    { day: "Wed", planned: 60, actual: 70 },
    { day: "Thu", planned: 40, actual: 50 },
    { day: "Fri", planned: 20, actual: 30 },
    { day: "Sat", planned: 0, actual: 15 },
  ];

  const COLORS = ["#22c55e", "#3b82f6", "#f59e0b"];

  return (
    <div
      className="min-h-screen bg-cover bg-center p-6"
      style={{ backgroundImage: `url(${background})` }}
    >
      {/* Header with Logo */}
      <header className="flex items-center justify-between mb-6 bg-black/50 p-4 rounded-2xl shadow-md">
        <img src={logo} alt="Lafrica Group Logo" className="h-16" />
        <h1 className="text-3xl font-bold text-white">Lafrica Group Dashboard</h1>
      </header>

      {/* Date Range Filter */}
      <div className="mb-6 flex gap-4">
        {["This Week", "This Month", "This Year"].map((range) => (
          <Button
            key={range}
            variant={dateRange === range ? "default" : "outline"}
            onClick={() => setDateRange(range)}
          >
            {range}
          </Button>
        ))}
      </div>

      {/* Dashboard Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {/* Task List with Progress Bars */}
        <Card className="bg-white/90 shadow-xl rounded-2xl">
          <CardHeader>
            <CardTitle>Tasks Overview</CardTitle>
          </CardHeader>
          <CardContent>
            {tasks.map((task, idx) => (
              <div key={idx} className="mb-4">
                <div className="flex justify-between mb-1">
                  <span>{task.name}</span>
                  <span className="text-sm">{task.progress}%</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-3">
                  <motion.div
                    className="h-3 rounded-full"
                    initial={{ width: 0 }}
                    animate={{ width: `${task.progress}%` }}
                    transition={{ duration: 1 }}
                    style={{
                      backgroundColor:
                        task.status === "Completed"
                          ? "#22c55e"
                          : task.status === "In Progress"
                          ? "#3b82f6"
                          : "#f59e0b",
                    }}
                  />
                </div>
                <p className="text-xs text-gray-600">
                  {task.team} • {task.region} • {task.status}
                </p>
              </div>
            ))}
          </CardContent>
        </Card>

        {/* Pie Chart - Task Status */}
        <Card className="bg-white/90 shadow-xl rounded-2xl">
          <CardHeader>
            <CardTitle>Task Status Distribution</CardTitle>
          </CardHeader>
          <CardContent>
            <PieChart width={250} height={250}>
              <Pie
                data={taskStatusData}
                cx="50%"
                cy="50%"
                labelLine={false}
                outerRadius={80}
                fill="#8884d8"
                dataKey="value"
              >
                {taskStatusData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </CardContent>
        </Card>

        {/* Weekly Progress Line Chart */}
        <Card className="bg-white/90 shadow-xl rounded-2xl">
          <CardHeader>
            <CardTitle>Weekly Progress</CardTitle>
          </CardHeader>
          <CardContent>
            <LineChart width={300} height={200} data={weeklyProgressData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="week" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="progress" stroke="#3b82f6" />
            </LineChart>
          </CardContent>
        </Card>

        {/* Burndown Chart */}
        <Card className="bg-white/90 shadow-xl rounded-2xl col-span-1 md:col-span-2">
          <CardHeader>
            <CardTitle>Burndown Chart (Planned vs Actual)</CardTitle>
          </CardHeader>
          <CardContent>
            <LineChart width={600} height={250} data={burndownData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="day" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="planned" stroke="#22c55e" />
              <Line type="monotone" dataKey="actual" stroke="#ef4444" />
            </LineChart>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

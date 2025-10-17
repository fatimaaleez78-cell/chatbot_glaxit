import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { analyticsAPI } from '../services/api';
import {
  ChartBarIcon,
  DocumentTextIcon,
  LightBulbIcon,
  EyeIcon,
  TrendingUpIcon,
  TrendingDownIcon,
} from '@heroicons/react/24/outline';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';

// Mock workspace ID - in real app, this would come from context or URL
const WORKSPACE_ID = 1;

const COLORS = ['#3B82F6', '#10B981', '#F59E0B', '#EF4444'];

export default function Dashboard() {
  const { data: dashboardStats, isLoading: statsLoading } = useQuery({
    queryKey: ['dashboard-stats', WORKSPACE_ID],
    queryFn: () => analyticsAPI.dashboard(WORKSPACE_ID).then(res => res.data),
  });

  const { data: performanceData, isLoading: performanceLoading } = useQuery({
    queryKey: ['performance-chart', WORKSPACE_ID],
    queryFn: () => analyticsAPI.performance(WORKSPACE_ID, 30).then(res => res.data),
  });

  const { data: aiEngineData, isLoading: aiEngineLoading } = useQuery({
    queryKey: ['ai-engines', WORKSPACE_ID],
    queryFn: () => analyticsAPI.aiEngines(WORKSPACE_ID).then(res => res.data),
  });

  if (statsLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  const stats = [
    {
      name: 'Total Prompts',
      value: dashboardStats?.total_prompts || 0,
      icon: LightBulbIcon,
      change: '+12%',
      changeType: 'positive',
    },
    {
      name: 'Content Generated',
      value: dashboardStats?.total_content || 0,
      icon: DocumentTextIcon,
      change: '+8%',
      changeType: 'positive',
    },
    {
      name: 'AI Visibility Score',
      value: `${Math.round(dashboardStats?.visibility_score || 0)}%`,
      icon: EyeIcon,
      change: '+5%',
      changeType: 'positive',
    },
    {
      name: 'Total Impressions',
      value: dashboardStats?.total_impressions || 0,
      icon: ChartBarIcon,
      change: '-2%',
      changeType: 'negative',
    },
  ];

  // Prepare chart data
  const chartData = performanceData?.labels?.map((label: string, index: number) => ({
    date: label,
    visibility: performanceData.datasets[0]?.data[index] || 0,
    seo: performanceData.datasets[1]?.data[index] || 0,
    impressions: performanceData.datasets[2]?.data[index] || 0,
  })) || [];

  // Prepare pie chart data for AI engines
  const pieData = [
    { name: 'ChatGPT', value: aiEngineData?.chatgpt_mentions || 0 },
    { name: 'Perplexity', value: aiEngineData?.perplexity_citations || 0 },
    { name: 'Google AI', value: aiEngineData?.google_ai_impressions || 0 },
  ].filter(item => item.value > 0);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="mt-1 text-sm text-gray-500">
          Overview of your AI SEO performance and content metrics
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => (
          <div key={stat.name} className="card">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <stat.icon className="h-6 w-6 text-gray-400" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="text-sm font-medium text-gray-500 truncate">
                    {stat.name}
                  </dt>
                  <dd className="flex items-baseline">
                    <div className="text-2xl font-semibold text-gray-900">
                      {stat.value}
                    </div>
                    <div className={`ml-2 flex items-baseline text-sm font-semibold ${
                      stat.changeType === 'positive' ? 'text-green-600' : 'text-red-600'
                    }`}>
                      {stat.changeType === 'positive' ? (
                        <TrendingUpIcon className="h-4 w-4 flex-shrink-0 self-center" />
                      ) : (
                        <TrendingDownIcon className="h-4 w-4 flex-shrink-0 self-center" />
                      )}
                      <span className="ml-1">{stat.change}</span>
                    </div>
                  </dd>
                </dl>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Usage Limits */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="card">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Monthly Usage</h3>
          <div className="space-y-4">
            <div>
              <div className="flex justify-between text-sm text-gray-600 mb-1">
                <span>Prompts Used</span>
                <span>{dashboardStats?.prompts_used_this_month || 0} / {dashboardStats?.prompt_limit || 0}</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div
                  className="bg-primary-600 h-2 rounded-full"
                  style={{
                    width: `${Math.min(
                      ((dashboardStats?.prompts_used_this_month || 0) / (dashboardStats?.prompt_limit || 1)) * 100,
                      100
                    )}%`
                  }}
                ></div>
              </div>
            </div>
            <div>
              <div className="flex justify-between text-sm text-gray-600 mb-1">
                <span>Content Generated</span>
                <span>{dashboardStats?.content_generated_this_month || 0} / {dashboardStats?.content_limit || 0}</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div
                  className="bg-green-600 h-2 rounded-full"
                  style={{
                    width: `${Math.min(
                      ((dashboardStats?.content_generated_this_month || 0) / (dashboardStats?.content_limit || 1)) * 100,
                      100
                    )}%`
                  }}
                ></div>
              </div>
            </div>
          </div>
        </div>

        <div className="card">
          <h3 className="text-lg font-medium text-gray-900 mb-4">AI Engine Distribution</h3>
          {aiEngineLoading ? (
            <div className="flex items-center justify-center h-32">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
            </div>
          ) : pieData.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <PieChart>
                <Pie
                  data={pieData}
                  cx="50%"
                  cy="50%"
                  innerRadius={40}
                  outerRadius={80}
                  paddingAngle={5}
                  dataKey="value"
                >
                  {pieData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="text-center text-gray-500 py-8">
              No AI engine data available
            </div>
          )}
        </div>
      </div>

      {/* Performance Chart */}
      <div className="card">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Performance Trends (Last 30 Days)</h3>
        {performanceLoading ? (
          <div className="flex items-center justify-center h-64">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
          </div>
        ) : chartData.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Line
                type="monotone"
                dataKey="visibility"
                stroke="#3B82F6"
                strokeWidth={2}
                name="Visibility Score"
              />
              <Line
                type="monotone"
                dataKey="seo"
                stroke="#10B981"
                strokeWidth={2}
                name="SEO Score"
              />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <div className="text-center text-gray-500 py-16">
            No performance data available. Start by tracking your AI visibility.
          </div>
        )}
      </div>

      {/* Quick Actions */}
      <div className="card">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Quick Actions</h3>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <button className="btn-primary">
            Create New Prompt
          </button>
          <button className="btn-secondary">
            Generate Content
          </button>
          <button className="btn-secondary">
            Track Visibility
          </button>
        </div>
      </div>
    </div>
  );
}
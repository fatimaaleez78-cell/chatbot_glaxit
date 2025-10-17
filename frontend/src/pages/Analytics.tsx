import React from 'react';
import { ChartBarIcon, PlayIcon } from '@heroicons/react/24/outline';

export default function Analytics() {
  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Analytics</h1>
          <p className="mt-1 text-sm text-gray-500">
            Track your AI search visibility and performance metrics
          </p>
        </div>
        <button className="btn-primary">
          <PlayIcon className="h-5 w-5 mr-2" />
          Track Visibility
        </button>
      </div>

      <div className="text-center py-12 card">
        <ChartBarIcon className="mx-auto h-12 w-12 text-gray-400" />
        <h3 className="mt-2 text-sm font-medium text-gray-900">No analytics data</h3>
        <p className="mt-1 text-sm text-gray-500">
          Start tracking your AI search visibility to see performance metrics.
        </p>
      </div>
    </div>
  );
}
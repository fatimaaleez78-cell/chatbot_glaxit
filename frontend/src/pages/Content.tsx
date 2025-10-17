import React from 'react';
import { DocumentTextIcon, PlusIcon } from '@heroicons/react/24/outline';

export default function Content() {
  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Content</h1>
          <p className="mt-1 text-sm text-gray-500">
            Generate and manage SEO-optimized content for AI search engines
          </p>
        </div>
        <button className="btn-primary">
          <PlusIcon className="h-5 w-5 mr-2" />
          Generate Content
        </button>
      </div>

      <div className="text-center py-12 card">
        <DocumentTextIcon className="mx-auto h-12 w-12 text-gray-400" />
        <h3 className="mt-2 text-sm font-medium text-gray-900">No content yet</h3>
        <p className="mt-1 text-sm text-gray-500">
          Start generating AI-optimized content for your SEO campaigns.
        </p>
      </div>
    </div>
  );
}
import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { promptAPI } from '../services/api';
import { LightBulbIcon, PlusIcon, SparklesIcon } from '@heroicons/react/24/outline';

// Mock workspace ID - in real app, this would come from context
const WORKSPACE_ID = 1;

interface Prompt {
  id: number;
  title: string;
  description?: string;
  base_prompt: string;
  status: string;
  total_variants: number;
  best_performance_score: number;
  created_at: string;
}

export default function Prompts() {
  const [selectedPrompt, setSelectedPrompt] = useState<Prompt | null>(null);

  const { data: prompts, isLoading } = useQuery({
    queryKey: ['prompts', WORKSPACE_ID],
    queryFn: () => promptAPI.list(WORKSPACE_ID).then(res => res.data),
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">AI Prompts</h1>
          <p className="mt-1 text-sm text-gray-500">
            Create and optimize prompts for different AI search engines
          </p>
        </div>
        <button className="btn-primary">
          <PlusIcon className="h-5 w-5 mr-2" />
          New Prompt
        </button>
      </div>

      {/* Prompts Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Prompts List */}
        <div className="lg:col-span-2">
          <div className="space-y-4">
            {prompts?.map((prompt: Prompt) => (
              <div
                key={prompt.id}
                className={`card cursor-pointer transition-all ${
                  selectedPrompt?.id === prompt.id ? 'ring-2 ring-primary-500' : 'hover:shadow-md'
                }`}
                onClick={() => setSelectedPrompt(prompt)}
              >
                <div className="flex items-start justify-between">
                  <div className="flex items-start space-x-3">
                    <LightBulbIcon className="h-6 w-6 text-primary-600 mt-1" />
                    <div className="flex-1">
                      <h3 className="text-lg font-medium text-gray-900">{prompt.title}</h3>
                      {prompt.description && (
                        <p className="text-sm text-gray-600 mt-1">{prompt.description}</p>
                      )}
                      <p className="text-sm text-gray-500 mt-2 line-clamp-2">
                        {prompt.base_prompt}
                      </p>
                    </div>
                  </div>
                  <div className="flex flex-col items-end space-y-2">
                    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                      prompt.status === 'active'
                        ? 'bg-green-100 text-green-800'
                        : prompt.status === 'draft'
                        ? 'bg-yellow-100 text-yellow-800'
                        : 'bg-gray-100 text-gray-800'
                    }`}>
                      {prompt.status}
                    </span>
                    <button className="text-primary-600 hover:text-primary-500">
                      <SparklesIcon className="h-5 w-5" />
                    </button>
                  </div>
                </div>
                
                <div className="mt-4 flex items-center justify-between text-sm text-gray-500">
                  <span>{prompt.total_variants} variants</span>
                  <span>Score: {Math.round(prompt.best_performance_score)}%</span>
                  <span>{new Date(prompt.created_at).toLocaleDateString()}</span>
                </div>
              </div>
            ))}
          </div>

          {prompts?.length === 0 && (
            <div className="text-center py-12 card">
              <LightBulbIcon className="mx-auto h-12 w-12 text-gray-400" />
              <h3 className="mt-2 text-sm font-medium text-gray-900">No prompts yet</h3>
              <p className="mt-1 text-sm text-gray-500">
                Create your first AI-optimized prompt to get started.
              </p>
              <div className="mt-6">
                <button className="btn-primary">
                  <PlusIcon className="h-5 w-5 mr-2" />
                  Create Prompt
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Prompt Details */}
        <div className="lg:col-span-1">
          {selectedPrompt ? (
            <div className="card">
              <h3 className="text-lg font-medium text-gray-900 mb-4">Prompt Details</h3>
              
              <div className="space-y-4">
                <div>
                  <h4 className="text-sm font-medium text-gray-700">Title</h4>
                  <p className="mt-1 text-sm text-gray-900">{selectedPrompt.title}</p>
                </div>
                
                {selectedPrompt.description && (
                  <div>
                    <h4 className="text-sm font-medium text-gray-700">Description</h4>
                    <p className="mt-1 text-sm text-gray-900">{selectedPrompt.description}</p>
                  </div>
                )}
                
                <div>
                  <h4 className="text-sm font-medium text-gray-700">Base Prompt</h4>
                  <div className="mt-1 p-3 bg-gray-50 rounded-md">
                    <p className="text-sm text-gray-900">{selectedPrompt.base_prompt}</p>
                  </div>
                </div>
                
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <h4 className="text-sm font-medium text-gray-700">Variants</h4>
                    <p className="mt-1 text-2xl font-semibold text-gray-900">
                      {selectedPrompt.total_variants}
                    </p>
                  </div>
                  <div>
                    <h4 className="text-sm font-medium text-gray-700">Best Score</h4>
                    <p className="mt-1 text-2xl font-semibold text-gray-900">
                      {Math.round(selectedPrompt.best_performance_score)}%
                    </p>
                  </div>
                </div>
                
                <div className="pt-4 space-y-2">
                  <button className="w-full btn-primary">
                    <SparklesIcon className="h-4 w-4 mr-2" />
                    Optimize Prompt
                  </button>
                  <button className="w-full btn-secondary">
                    View Variants
                  </button>
                  <button className="w-full btn-secondary">
                    Edit Prompt
                  </button>
                </div>
              </div>
            </div>
          ) : (
            <div className="card">
              <div className="text-center py-8">
                <LightBulbIcon className="mx-auto h-12 w-12 text-gray-400" />
                <h3 className="mt-2 text-sm font-medium text-gray-900">Select a prompt</h3>
                <p className="mt-1 text-sm text-gray-500">
                  Choose a prompt from the list to view details and manage variants.
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
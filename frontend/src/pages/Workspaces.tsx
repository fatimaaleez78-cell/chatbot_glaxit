import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { workspaceAPI } from '../services/api';
import { PlusIcon, FolderIcon } from '@heroicons/react/24/outline';
import toast from 'react-hot-toast';

interface Workspace {
  id: number;
  name: string;
  description?: string;
  website_url?: string;
  industry?: string;
  is_active: boolean;
  created_at: string;
}

export default function Workspaces() {
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    website_url: '',
    industry: '',
    target_keywords: '',
  });

  const queryClient = useQueryClient();

  const { data: workspaces, isLoading } = useQuery({
    queryKey: ['workspaces'],
    queryFn: () => workspaceAPI.list().then(res => res.data),
  });

  const createMutation = useMutation({
    mutationFn: workspaceAPI.create,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workspaces'] });
      setShowCreateForm(false);
      setFormData({
        name: '',
        description: '',
        website_url: '',
        industry: '',
        target_keywords: '',
      });
      toast.success('Workspace created successfully!');
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Failed to create workspace');
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    
    const keywords = formData.target_keywords
      ? JSON.stringify(formData.target_keywords.split(',').map(k => k.trim()))
      : null;

    createMutation.mutate({
      ...formData,
      target_keywords: keywords,
    });
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    });
  };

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
          <h1 className="text-2xl font-bold text-gray-900">Workspaces</h1>
          <p className="mt-1 text-sm text-gray-500">
            Manage your SEO projects and organize your content by workspace
          </p>
        </div>
        <button
          onClick={() => setShowCreateForm(true)}
          className="btn-primary"
        >
          <PlusIcon className="h-5 w-5 mr-2" />
          New Workspace
        </button>
      </div>

      {/* Create Workspace Form */}
      {showCreateForm && (
        <div className="card">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Create New Workspace</h3>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="name" className="label">
                  Workspace Name *
                </label>
                <input
                  type="text"
                  name="name"
                  id="name"
                  required
                  className="input"
                  value={formData.name}
                  onChange={handleChange}
                  placeholder="My SEO Project"
                />
              </div>
              <div>
                <label htmlFor="website_url" className="label">
                  Website URL
                </label>
                <input
                  type="url"
                  name="website_url"
                  id="website_url"
                  className="input"
                  value={formData.website_url}
                  onChange={handleChange}
                  placeholder="https://example.com"
                />
              </div>
            </div>
            
            <div>
              <label htmlFor="description" className="label">
                Description
              </label>
              <textarea
                name="description"
                id="description"
                rows={3}
                className="input"
                value={formData.description}
                onChange={handleChange}
                placeholder="Brief description of this workspace..."
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="industry" className="label">
                  Industry
                </label>
                <input
                  type="text"
                  name="industry"
                  id="industry"
                  className="input"
                  value={formData.industry}
                  onChange={handleChange}
                  placeholder="Technology, Healthcare, etc."
                />
              </div>
              <div>
                <label htmlFor="target_keywords" className="label">
                  Target Keywords
                </label>
                <input
                  type="text"
                  name="target_keywords"
                  id="target_keywords"
                  className="input"
                  value={formData.target_keywords}
                  onChange={handleChange}
                  placeholder="keyword1, keyword2, keyword3"
                />
                <p className="mt-1 text-xs text-gray-500">Separate keywords with commas</p>
              </div>
            </div>

            <div className="flex justify-end space-x-3">
              <button
                type="button"
                onClick={() => setShowCreateForm(false)}
                className="btn-secondary"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={createMutation.isPending}
                className="btn-primary"
              >
                {createMutation.isPending ? 'Creating...' : 'Create Workspace'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Workspaces Grid */}
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {workspaces?.map((workspace: Workspace) => (
          <div key={workspace.id} className="card hover:shadow-md transition-shadow cursor-pointer">
            <div className="flex items-center mb-4">
              <FolderIcon className="h-8 w-8 text-primary-600" />
              <div className="ml-3">
                <h3 className="text-lg font-medium text-gray-900">{workspace.name}</h3>
                <p className="text-sm text-gray-500">
                  Created {new Date(workspace.created_at).toLocaleDateString()}
                </p>
              </div>
            </div>
            
            {workspace.description && (
              <p className="text-sm text-gray-600 mb-3">{workspace.description}</p>
            )}
            
            {workspace.website_url && (
              <p className="text-sm text-primary-600 mb-3">
                <a href={workspace.website_url} target="_blank" rel="noopener noreferrer">
                  {workspace.website_url}
                </a>
              </p>
            )}
            
            <div className="flex items-center justify-between">
              <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                workspace.is_active 
                  ? 'bg-green-100 text-green-800' 
                  : 'bg-gray-100 text-gray-800'
              }`}>
                {workspace.is_active ? 'Active' : 'Inactive'}
              </span>
              
              <button className="text-sm text-primary-600 hover:text-primary-500">
                Manage
              </button>
            </div>
          </div>
        ))}
      </div>

      {workspaces?.length === 0 && (
        <div className="text-center py-12">
          <FolderIcon className="mx-auto h-12 w-12 text-gray-400" />
          <h3 className="mt-2 text-sm font-medium text-gray-900">No workspaces</h3>
          <p className="mt-1 text-sm text-gray-500">
            Get started by creating your first workspace.
          </p>
          <div className="mt-6">
            <button
              onClick={() => setShowCreateForm(true)}
              className="btn-primary"
            >
              <PlusIcon className="h-5 w-5 mr-2" />
              New Workspace
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
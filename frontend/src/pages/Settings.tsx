import React from 'react';
import { useAuth } from '../contexts/AuthContext';
import { CogIcon } from '@heroicons/react/24/outline';

export default function Settings() {
  const { user } = useAuth();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Settings</h1>
        <p className="mt-1 text-sm text-gray-500">
          Manage your account and application preferences
        </p>
      </div>

      <div className="card">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Account Information</h3>
        <div className="space-y-4">
          <div>
            <label className="label">Full Name</label>
            <input
              type="text"
              className="input"
              value={user?.full_name || ''}
              readOnly
            />
          </div>
          <div>
            <label className="label">Email</label>
            <input
              type="email"
              className="input"
              value={user?.email || ''}
              readOnly
            />
          </div>
          <div>
            <label className="label">Plan</label>
            <input
              type="text"
              className="input"
              value={user?.plan_type || ''}
              readOnly
            />
          </div>
        </div>
      </div>

      <div className="card">
        <h3 className="text-lg font-medium text-gray-900 mb-4">API Integrations</h3>
        <p className="text-sm text-gray-500 mb-4">
          Configure your API keys for external services
        </p>
        <div className="space-y-4">
          <div>
            <label className="label">OpenAI API Key</label>
            <input
              type="password"
              className="input"
              placeholder="sk-..."
            />
          </div>
          <div>
            <label className="label">Google Search Console</label>
            <button className="btn-secondary">
              Connect Account
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
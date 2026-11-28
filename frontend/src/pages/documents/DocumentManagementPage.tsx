import React, { useState } from 'react';
import { FolderGit2, FileText, Download, Upload, Shield, Lock, Search, Eye } from 'lucide-react';

interface VaultDocument {
  id: string;
  name: string;
  category: 'LEGAL' | 'HR_POLICY' | 'TAX_GST' | 'CLIENT_CONTRACT';
  size: string;
  version: string;
  uploadedBy: string;
  updatedAt: string;
  accessRole: string;
}

export const DocumentManagementPage: React.FC = () => {
  const [searchTerm, setSearchTerm] = useState('');

  const documents: VaultDocument[] = [
    {
      id: 'doc-1',
      name: 'HUMEEN OS Master Services Agreement (MSA) v2.4.pdf',
      category: 'LEGAL',
      size: '2.4 MB',
      version: 'v2.4',
      uploadedBy: 'Founder Office',
      updatedAt: '2026-11-18',
      accessRole: 'Executive Only',
    },
    {
      id: 'doc-2',
      name: 'Tamil Nadu GST State Registration Certificate (33AABCH...).pdf',
      category: 'TAX_GST',
      size: '1.1 MB',
      version: 'v1.0',
      uploadedBy: 'Finance Dept',
      updatedAt: '2026-10-12',
      accessRole: 'Finance & Founder',
    },
    {
      id: 'doc-3',
      name: 'HUMEEN Employee Handbook & Code of Conduct 2026.pdf',
      category: 'HR_POLICY',
      size: '4.8 MB',
      version: 'v3.1',
      uploadedBy: 'J. Anitha (HR)',
      updatedAt: '2026-11-01',
      accessRole: 'All Employees',
    },
    {
      id: 'doc-4',
      name: 'Apex Logistics Chennai SOW & Technical Milestone Schedule.pdf',
      category: 'CLIENT_CONTRACT',
      size: '3.2 MB',
      version: 'v1.2',
      uploadedBy: 'Enterprise Sales',
      updatedAt: '2026-11-20',
      accessRole: 'Sales & Executive',
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <FolderGit2 className="w-6 h-6 text-primary" />
            <h1 className="text-2xl font-bold text-gray-900">Document Vault & Secure Records</h1>
          </div>
          <p className="text-sm text-gray-500 mt-1">
            Encrypted cloud document storage, client contracts, compliance certificates, and version control.
          </p>
        </div>
        <button className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-sm">
          <Upload className="w-4 h-4" />
          <span>Upload Document</span>
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Total Vault Files</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">142 Documents</div>
          <div className="text-xs text-primary font-medium mt-1">12.8 GB Encrypted Storage</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Compliance Vault</div>
          <div className="text-2xl font-bold text-emerald-600 mt-2">100% Up-to-date</div>
          <div className="text-xs text-text-muted mt-1">GST, ROC, MCA filings</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Active Contracts</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">28 MSAs</div>
          <div className="text-xs text-text-muted mt-1">Digitally signed</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Access Guard</div>
          <div className="text-2xl font-bold text-emerald-600 mt-2">RBAC Locked</div>
          <div className="text-xs text-text-muted mt-1">Role-segregated encryption</div>
        </div>
      </div>

      <div className="bg-white border border-border rounded-xl shadow-xs overflow-hidden">
        <div className="p-4 border-b border-border flex items-center justify-between">
          <div className="relative w-80">
            <Search className="w-4 h-4 text-gray-400 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search records, contracts, policies..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-9 pr-4 py-1.5 text-sm border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary/20"
            />
          </div>
        </div>
        <table className="w-full text-sm text-left">
          <thead className="bg-gray-50 text-xs font-semibold text-gray-500 uppercase border-b border-border">
            <tr>
              <th className="px-6 py-3">Document Name</th>
              <th className="px-6 py-3">Category</th>
              <th className="px-6 py-3">Size & Version</th>
              <th className="px-6 py-3">Access Level</th>
              <th className="px-6 py-3">Last Modified</th>
              <th className="px-6 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {documents
              .filter((d) => d.name.toLowerCase().includes(searchTerm.toLowerCase()))
              .map((d) => (
                <tr key={d.id} className="hover:bg-gray-50 transition-colors">
                  <td className="px-6 py-4">
                    <div className="flex items-center space-x-2 font-medium text-gray-900">
                      <FileText className="w-4 h-4 text-primary flex-shrink-0" />
                      <span>{d.name}</span>
                    </div>
                  </td>
                  <td className="px-6 py-4 text-xs font-medium text-gray-600">{d.category.replace('_', ' ')}</td>
                  <td className="px-6 py-4 text-xs font-mono text-gray-500">{d.size} • {d.version}</td>
                  <td className="px-6 py-4">
                    <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-gray-100 text-gray-700 flex items-center space-x-1 w-max">
                      <Lock className="w-3 h-3 text-gray-500" />
                      <span>{d.accessRole}</span>
                    </span>
                  </td>
                  <td className="px-6 py-4 text-xs text-gray-600">{d.updatedAt}</td>
                  <td className="px-6 py-4 text-right">
                    <button className="text-xs font-medium text-primary hover:underline inline-flex items-center space-x-1">
                      <Download className="w-3 h-3" />
                      <span>Download</span>
                    </button>
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

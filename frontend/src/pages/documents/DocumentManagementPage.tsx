import React, { useState } from 'react';
import { FolderGit2, FileText, Download, Upload, Shield, Lock, Search, Eye } from 'lucide-react';
import { useAuthStore } from '../../stores/authStore';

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
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [notification, setNotification] = useState<string | null>(null);

  const [documentsList, setDocumentsList] = useState<VaultDocument[]>([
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
  ]);

  const [newDoc, setNewDoc] = useState({
    name: '',
    category: 'LEGAL' as const,
  });

  const handleUpload = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newDoc.name) return;
    const created: VaultDocument = {
      id: `doc-${documentsList.length + 1}`,
      name: newDoc.name.endsWith('.pdf') ? newDoc.name : `${newDoc.name}.pdf`,
      category: newDoc.category,
      size: '1.8 MB',
      version: 'v1.0',
      uploadedBy: 'Founder / Admin',
      updatedAt: new Date().toISOString().slice(0, 10),
      accessRole: 'All Employees',
    };
    setDocumentsList([created, ...documentsList]);
    setShowUploadModal(false);
    setNewDoc({ name: '', category: 'LEGAL' });
    setNotification(`Document "${created.name}" encrypted and securely uploaded!`);
    setTimeout(() => setNotification(null), 3500);
  };

  const { user } = useAuthStore();
  const roles = user?.roles || [];
  const isExec = roles.some((r) => ['Founder', 'Super Admin', 'Branch Manager'].includes(r));
  const isFinance = roles.includes('Finance Manager');
  const isSales = roles.includes('Sales Manager');

  const canViewDoc = (accessLevel: string) => {
    if (isExec) return true;
    if (accessLevel === 'All Employees') return true;
    if (isFinance && accessLevel === 'Finance & Founder') return true;
    if (isSales && accessLevel === 'Sales & Executive') return true;
    return false;
  };

  const filteredDocs = documentsList.filter(d =>
    canViewDoc(d.accessRole) && (
      d.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      d.category.toLowerCase().includes(searchTerm.toLowerCase())
    )
  );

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
        <button 
          type="button"
          onClick={() => setShowUploadModal(true)}
          className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-sm"
        >
          <Upload className="w-4 h-4" />
          <span>Upload Document</span>
        </button>
      </div>

      {notification && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold rounded-lg flex items-center justify-between">
          <span>{notification}</span>
          <button onClick={() => setNotification(null)} className="text-emerald-600 hover:text-emerald-900 font-bold">×</button>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Total Vault Files</div>
          <div className="text-lg sm:text-xl font-bold text-gray-900 mt-2 break-words">142 Documents</div>
          <div className="text-xs text-primary font-medium mt-1">12.8 GB Encrypted Storage</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Compliance Vault</div>
          <div className="text-lg sm:text-xl font-bold text-emerald-600 mt-2 break-words">100% Up-to-date</div>
          <div className="text-xs text-text-muted mt-1">GST, ROC, MCA filings</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Active Contracts</div>
          <div className="text-lg sm:text-xl font-bold text-gray-900 mt-2 break-words">28 MSAs</div>
          <div className="text-xs text-text-muted mt-1">Digitally signed</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Access Guard</div>
          <div className="text-lg sm:text-xl font-bold text-emerald-600 mt-2 break-words">RBAC Locked</div>
          <div className="text-xs text-text-muted mt-1">Role-segregated encryption</div>
        </div>
      </div>

      <div className="bg-white border border-border rounded-xl shadow-xs overflow-hidden">
        <div className="p-4 border-b border-border flex items-center justify-between">
          <div className="relative w-full sm:w-80">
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
        <div className="w-full overflow-x-auto">
        <table className="w-full min-w-[780px] text-sm text-left">
          <thead className="bg-gray-50 text-xs font-semibold text-gray-500 uppercase border-b border-border">
            <tr>
              <th className="px-6 py-3 whitespace-nowrap">Document Name</th>
              <th className="px-6 py-3 whitespace-nowrap">Category</th>
              <th className="px-6 py-3 whitespace-nowrap">Size & Version</th>
              <th className="px-6 py-3 whitespace-nowrap">Access Level</th>
              <th className="px-6 py-3 whitespace-nowrap">Last Modified</th>
              <th className="px-6 py-3 text-right whitespace-nowrap">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {filteredDocs.map((d) => (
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
                    <button 
                      type="button"
                      onClick={() => {
                        setNotification(`Decrypted download initiated for "${d.name}"`);
                        setTimeout(() => setNotification(null), 3000);
                      }}
                      className="text-xs font-semibold text-primary hover:text-primary-hover inline-flex items-center space-x-1 transition-colors"
                    >
                      <Download className="w-3.5 h-3.5" />
                      <span>Download</span>
                    </button>
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
        </div>
      </div>

      {/* Upload Document Modal */}
      {showUploadModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-navy/40 backdrop-blur-xs">
          <div className="bg-white rounded-lg border border-border shadow-xl max-w-md w-full p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <h3 className="text-base font-bold text-navy">Upload Secure Record to Vault</h3>
              <button onClick={() => setShowUploadModal(false)} className="text-text-muted hover:text-text-main text-lg font-bold">×</button>
            </div>
            <form onSubmit={handleUpload} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-text-main mb-1">Document Title</label>
                <input 
                  type="text" 
                  required
                  placeholder="e.g. Coimbatore Regional Lease Agreement 2026.pdf" 
                  value={newDoc.name}
                  onChange={(e) => setNewDoc({ ...newDoc, name: e.target.value })}
                  className="w-full text-xs p-2 border border-border rounded focus:outline-none focus:ring-1 focus:ring-primary"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-text-main mb-1">Category</label>
                <select
                  value={newDoc.category}
                  onChange={(e: any) => setNewDoc({ ...newDoc, category: e.target.value })}
                  className="w-full text-xs p-2 border border-border rounded focus:outline-none focus:ring-1 focus:ring-primary"
                >
                  <option value="LEGAL">LEGAL &amp; CONTRACTS</option>
                  <option value="HR_POLICY">HR POLICIES</option>
                  <option value="TAX_GST">TAX &amp; GST COMPLIANCE</option>
                  <option value="CLIENT_CONTRACT">CLIENT CONTRACTS</option>
                </select>
              </div>
              <div className="flex items-center justify-end space-x-2 pt-3 border-t border-border">
                <button 
                  type="button" 
                  onClick={() => setShowUploadModal(false)}
                  className="px-3 py-1.5 text-xs border border-border rounded text-text-muted hover:bg-surface-secondary"
                >
                  Cancel
                </button>
                <button 
                  type="submit"
                  className="px-4 py-1.5 text-xs bg-primary hover:bg-primary-hover text-white rounded font-semibold shadow-xs"
                >
                  Encrypt &amp; Upload
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

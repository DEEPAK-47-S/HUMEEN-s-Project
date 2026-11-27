import { create } from 'zustand';
import { User } from '../types';

interface AuthState {
  user: User | null;
  token: string | null;
  activeBranchId: string | null; // null means 'ALL'
  setAuth: (user: User, token: string) => void;
  setActiveBranchId: (branchId: string | null) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: JSON.parse(localStorage.getItem('humeen_user') || 'null'),
  token: localStorage.getItem('humeen_token') || null,
  activeBranchId: localStorage.getItem('humeen_branch') || null,

  setAuth: (user, token) => {
    localStorage.setItem('humeen_user', JSON.stringify(user));
    localStorage.setItem('humeen_token', token);
    set({ user, token, activeBranchId: user.default_branch_id || null });
  },

  setActiveBranchId: (branchId) => {
    if (branchId) {
      localStorage.setItem('humeen_branch', branchId);
    } else {
      localStorage.removeItem('humeen_branch');
    }
    set({ activeBranchId: branchId });
  },

  logout: () => {
    localStorage.removeItem('humeen_user');
    localStorage.removeItem('humeen_token');
    localStorage.removeItem('humeen_branch');
    set({ user: null, token: null, activeBranchId: null });
  },
}));

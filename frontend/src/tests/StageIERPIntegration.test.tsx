import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';

import { FinancePage } from '../pages/finance/FinancePage';
import { SupportDeskPage } from '../pages/support/SupportDeskPage';
import { ProcurementPage } from '../pages/procurement/ProcurementPage';
import { AssetsInventoryPage } from '../pages/assets/AssetsInventoryPage';

import api from '../services/api';
import { useAuthStore } from '../stores/authStore';

vi.mock('../services/api');

describe('Stage I: Complete Frontend–Backend ERP Integration Tests', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    useAuthStore.setState({
      user: {
        id: 'usr-founder-001',
        email: 'founder@humeen.com',
        full_name: 'S. Ramanathan',
        role: 'FOUNDER',
        company_id: 'comp-1001',
        is_active: true,
      } as any,
      token: 'jwt-mock-founder-token',
      activeBranchId: 'br-hq-01',
    });
  });

  // ----------------------------------------------------
  // 1. FINANCE ERP MODULE
  // ----------------------------------------------------
  describe('FinancePage Integration', () => {
    it('fetches and displays live finance summary, invoices, and cash flow', async () => {
      (api.get as any).mockImplementation((url: string) => {
        if (url === '/finance/summary') {
          return Promise.resolve({
            data: {
              total_receivables: 1500000,
              total_payables: 450000,
              net_operating_cash: 1050000,
              active_currency: 'INR',
              unreconciled_transactions: 0,
            },
          });
        }
        if (url.startsWith('/finance/invoices')) {
          return Promise.resolve({
            data: {
              total: 1,
              invoices: [
                {
                  id: 'inv-001',
                  invoice_number: 'INV-2026-0001',
                  client_name: 'Apex Global Logistics Pvt Ltd',
                  subtotal: 500000,
                  tax_amount: 90000,
                  total_amount: 590000,
                  paid_amount: 0,
                  status: 'PENDING_APPROVAL',
                  payment_status: 'UNPAID',
                  due_date: '2026-12-15',
                  items: [],
                },
              ],
            },
          });
        }
        if (url === '/finance/cash-flow') {
          return Promise.resolve({
            data: [
              {
                id: 'cf-001',
                entry_date: '2026-11-28',
                category: 'Operating',
                flow_type: 'INFLOW',
                amount: 500000,
                description: 'Client retainer invoice settlement',
              },
            ],
          });
        }
        return Promise.resolve({ data: [] });
      });

      render(
        <MemoryRouter>
          <FinancePage />
        </MemoryRouter>
      );

      // Verify KPI Summary Cards
      await waitFor(() => {
        expect(screen.getByText('Finance & Accounting')).toBeDefined();
        expect(screen.getByText('INV-2026-0001')).toBeDefined();
        expect(screen.getByText('Apex Global Logistics Pvt Ltd')).toBeDefined();
      });

      // Verify Level B Founder Approve button is visible for PENDING_APPROVAL
      expect(screen.getByText('Approve (Level B)')).toBeDefined();

      // Trigger Founder Level B approval call
      (api.post as any).mockResolvedValueOnce({
        data: {
          id: 'inv-001',
          status: 'APPROVED',
          message: 'Level B approval recorded',
        },
      });

      fireEvent.click(screen.getByText('Approve (Level B)'));

      await waitFor(() => {
        expect(api.post).toHaveBeenCalledWith(
          '/finance/invoices/inv-001/approve',
          expect.objectContaining({ notes: 'Approved for issuance by Founder' })
        );
      });
    });
  });

  // ----------------------------------------------------
  // 2. SUPPORT DESK MODULE
  // ----------------------------------------------------
  describe('SupportDeskPage Integration', () => {
    it('fetches and displays live support tickets, summary KPIs, and posts comments', async () => {
      (api.get as any).mockImplementation((url: string) => {
        if (url === '/support/summary') {
          return Promise.resolve({
            data: {
              total_tickets: 8,
              open_tickets: 3,
              in_progress_tickets: 2,
              resolved_tickets: 3,
              critical_sla_count: 1,
            },
          });
        }
        if (url === '/support/tickets') {
          return Promise.resolve({
            data: [
              {
                id: 't-101',
                company_id: 'comp-1001',
                ticket_number: 'TICK-9081',
                title: 'Client webhook timeout on invoice notification',
                category: 'SOFTWARE_BUG',
                priority: 'HIGH',
                status: 'OPEN',
                contact_name: 'Apex Logistics',
                contact_email: 'tech@apexlogistics.in',
                sla_due_date: new Date(Date.now() + 3600000 * 4).toISOString(),
                created_at: new Date().toISOString(),
                updated_at: new Date().toISOString(),
                comments: [],
              },
            ],
          });
        }
        return Promise.resolve({ data: [] });
      });

      render(
        <MemoryRouter>
          <SupportDeskPage />
        </MemoryRouter>
      );

      // Verify Summary and Tickets Rendered
      await waitFor(() => {
        expect(screen.getByText('Support Desk & Service SLAs')).toBeDefined();
        expect(screen.getByText('TICK-9081')).toBeDefined();
        expect(screen.getByText('Client webhook timeout on invoice notification')).toBeDefined();
      });

      // Status update to IN_PROGRESS
      (api.patch as any).mockResolvedValueOnce({
        data: {
          id: 't-101',
          ticket_number: 'TICK-9081',
          title: 'Client webhook timeout on invoice notification',
          category: 'SOFTWARE_BUG',
          priority: 'HIGH',
          status: 'IN_PROGRESS',
          comments: [],
        },
      });

      const assignBtn = screen.getByText('Assign & Work');
      fireEvent.click(assignBtn);

      await waitFor(() => {
        expect(api.patch).toHaveBeenCalledWith(
          '/support/tickets/t-101',
          expect.objectContaining({ status: 'IN_PROGRESS' })
        );
      });
    });
  });

  // ----------------------------------------------------
  // 3. PROCUREMENT & VENDOR MODULE
  // ----------------------------------------------------
  describe('ProcurementPage Integration', () => {
    it('fetches purchase requests, orders, vendors, and executes Level B approval', async () => {
      (api.get as any).mockImplementation((url: string) => {
        if (url === '/procurement/summary') {
          return Promise.resolve({
            data: {
              total_vendors: 5,
              total_purchase_requests: 4,
              pending_approvals: 1,
              approved_pos: 3,
              total_po_spend: 1250000,
            },
          });
        }
        if (url === '/procurement/purchase-requests') {
          return Promise.resolve({
            data: [
              {
                id: 'pr-001',
                company_id: 'comp-1001',
                pr_number: 'PR-2026-0001',
                title: 'Dell High-Performance AI Laptops',
                vendor_name: 'Dell Enterprise India',
                estimated_budget: 875000,
                status: 'PENDING_APPROVAL',
                justification: 'Quarterly hardware refresh for AI team',
                created_at: new Date().toISOString(),
                items: [
                  {
                    id: 'pri-001',
                    description: 'Dell XPS 15 32GB',
                    quantity: 5,
                    estimated_unit_price: 175000,
                    estimated_total: 875000,
                  },
                ],
              },
            ],
          });
        }
        if (url === '/procurement/purchase-orders') {
          return Promise.resolve({
            data: [
              {
                id: 'po-001',
                po_number: 'PO-2026-0001',
                total_amount: 875000,
                status: 'ISSUED',
                issued_at: new Date().toISOString(),
              },
            ],
          });
        }
        if (url === '/procurement/vendors') {
          return Promise.resolve({
            data: [
              {
                id: 'ven-001',
                name: 'Dell Enterprise India',
                gstin: '33AAAAA0000A1Z5',
                contact_person: 'R. K. Sharma',
                email: 'rk.sharma@dell.com',
                phone: '+91 98400 11223',
                is_active: true,
                created_at: new Date().toISOString(),
              },
            ],
          });
        }
        return Promise.resolve({ data: [] });
      });

      render(
        <MemoryRouter>
          <ProcurementPage />
        </MemoryRouter>
      );

      // Verify PR loaded and Level B button rendered for Founder
      await waitFor(() => {
        expect(screen.getByText('Procurement & Vendor Management')).toBeDefined();
        expect(screen.getByText('PR-2026-0001')).toBeDefined();
        expect(screen.getByText('Dell High-Performance AI Laptops')).toBeDefined();
        expect(screen.getByText('Approve (Level B)')).toBeDefined();
      });

      // Execute Level B approval
      (api.post as any).mockResolvedValueOnce({
        data: {
          id: 'pr-001',
          status: 'APPROVED',
        },
      });

      fireEvent.click(screen.getByText('Approve (Level B)'));

      await waitFor(() => {
        expect(api.post).toHaveBeenCalledWith(
          '/procurement/purchase-requests/pr-001/approve',
          expect.objectContaining({ action: 'APPROVE' })
        );
      });
    });
  });

  // ----------------------------------------------------
  // 4. ASSETS & INVENTORY MODULE
  // ----------------------------------------------------
  describe('AssetsInventoryPage Integration', () => {
    it('fetches live inventory items, stock movements, and registers stock operations', async () => {
      (api.get as any).mockImplementation((url: string) => {
        if (url === '/inventory/summary') {
          return Promise.resolve({
            data: {
              total_items: 12,
              total_units_in_stock: 45,
              low_stock_items: 2,
              inventory_valuation: 3200000,
            },
          });
        }
        if (url === '/inventory/items') {
          return Promise.resolve({
            data: [
              {
                id: 'inv-item-001',
                item_code: 'LAP-M3-01',
                name: 'MacBook Pro 16" M3 Max 64GB',
                category: 'IT Equipment',
                unit: 'Unit',
                current_stock: 5,
                reorder_level: 2,
                unit_cost: 250000,
                created_at: new Date().toISOString(),
                updated_at: new Date().toISOString(),
              },
            ],
          });
        }
        if (url === '/inventory/movements') {
          return Promise.resolve({
            data: [
              {
                id: 'mov-001',
                inventory_item_id: 'inv-item-001',
                movement_type: 'IN',
                quantity: 5,
                unit_cost: 250000,
                notes: 'Procured initial buffer batch',
                created_at: new Date().toISOString(),
              },
            ],
          });
        }
        return Promise.resolve({ data: [] });
      });

      render(
        <MemoryRouter>
          <AssetsInventoryPage />
        </MemoryRouter>
      );

      // Verify Hardware Catalog rendered
      await waitFor(() => {
        expect(screen.getByText('Assets & Hardware Inventory')).toBeDefined();
        expect(screen.getByText('LAP-M3-01')).toBeDefined();
        expect(screen.getByText('MacBook Pro 16" M3 Max 64GB')).toBeDefined();
      });

      // Click OUT button to open deployment movement modal
      const outButton = screen.getByTitle('Stock OUT (Assign / Deploy)');
      fireEvent.click(outButton);

      await waitFor(() => {
        expect(screen.getByText('Log Stock Movement: LAP-M3-01')).toBeDefined();
      });

      // Submit stock movement
      (api.post as any).mockResolvedValueOnce({
        data: {
          id: 'mov-002',
          item_code: 'LAP-M3-01',
          movement_type: 'OUT',
          quantity: 1,
        },
      });

      const recordButton = screen.getByText('Record Movement');
      fireEvent.click(recordButton);

      await waitFor(() => {
        expect(api.post).toHaveBeenCalledWith(
          '/inventory/movement',
          expect.objectContaining({
            item_code: 'LAP-M3-01',
            movement_type: 'OUT',
            quantity: 1,
          })
        );
      });
    });
  });
});

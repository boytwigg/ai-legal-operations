import React from 'react';
import { DollarSign, Receipt, TrendingUp, Percent, Clock } from 'lucide-react';
import type { InvoiceRecord, TimeEntryRecord } from '../types';

interface BillingProps {
  invoices: InvoiceRecord[];
  timeEntries: TimeEntryRecord[];
}

function formatCurrency(amount: number): string {
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(amount);
}

function formatCurrencyFull(amount: number): string {
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(amount);
}

function formatDate(dateStr: string | null): string {
  if (!dateStr) return '—';
  const d = new Date(dateStr);
  if (isNaN(d.getTime())) return dateStr;
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

const invoiceStatusBadge = (status: string): string => {
  switch (status) {
    case 'Paid': return 'badge-success';
    case 'Partially Paid': return 'badge-info';
    case 'Sent': return 'badge-primary';
    case 'Viewed': return 'badge-secondary';
    case 'Overdue': return 'badge-error';
    case 'Draft': return 'badge-ghost';
    case 'Void': return 'badge-neutral';
    case 'Written Off': return 'badge-neutral';
    default: return 'badge-ghost';
  }
};

const Billing: React.FC<BillingProps> = ({ invoices, timeEntries }) => {
  const totalBilled = invoices.reduce((sum, inv) => sum + inv.amountDue, 0);
  const totalCollected = invoices.reduce((sum, inv) => sum + inv.amountPaid, 0);
  const outstanding = totalBilled - totalCollected;
  const collectionRate = totalBilled > 0 ? (totalCollected / totalBilled) * 100 : 0;

  const totalHours = timeEntries.reduce((sum, te) => sum + te.hours, 0);
  const billableHours = timeEntries.filter((te) => te.billable).reduce((sum, te) => sum + te.hours, 0);
  const totalTimeRevenue = timeEntries.reduce((sum, te) => sum + te.amount, 0);

  // Sort invoices by date desc
  const sortedInvoices = [...invoices].sort((a, b) => {
    if (!a.invoiceDate) return 1;
    if (!b.invoiceDate) return -1;
    return new Date(b.invoiceDate).getTime() - new Date(a.invoiceDate).getTime();
  });

  return (
    <div className="space-y-6">
      {/* Summary Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="card bg-base-200 shadow-sm">
          <div className="card-body p-4">
            <div className="flex items-center gap-2 text-base-content/60">
              <Receipt size={16} />
              <span className="text-xs font-medium uppercase tracking-wide">Total Billed</span>
            </div>
            <div className="text-2xl font-bold mt-1">{formatCurrency(totalBilled)}</div>
            <div className="text-xs text-base-content/50">{invoices.length} invoices</div>
          </div>
        </div>

        <div className="card bg-base-200 shadow-sm">
          <div className="card-body p-4">
            <div className="flex items-center gap-2 text-success">
              <DollarSign size={16} />
              <span className="text-xs font-medium uppercase tracking-wide">Collected</span>
            </div>
            <div className="text-2xl font-bold mt-1">{formatCurrency(totalCollected)}</div>
            <div className="text-xs text-base-content/50">Payments received</div>
          </div>
        </div>

        <div className="card bg-base-200 shadow-sm">
          <div className="card-body p-4">
            <div className="flex items-center gap-2 text-warning">
              <TrendingUp size={16} />
              <span className="text-xs font-medium uppercase tracking-wide">Outstanding</span>
            </div>
            <div className="text-2xl font-bold mt-1">{formatCurrency(outstanding)}</div>
            <div className="text-xs text-base-content/50">Balance due</div>
          </div>
        </div>

        <div className="card bg-base-200 shadow-sm">
          <div className="card-body p-4">
            <div className="flex items-center gap-2 text-info">
              <Percent size={16} />
              <span className="text-xs font-medium uppercase tracking-wide">Collection Rate</span>
            </div>
            <div className="text-2xl font-bold mt-1">{collectionRate.toFixed(1)}%</div>
            <div className="text-xs text-base-content/50">Of billed amount</div>
          </div>
        </div>
      </div>

      {/* Time Entries Summary */}
      {timeEntries.length > 0 && (
        <div className="card bg-base-200 shadow-sm">
          <div className="card-body p-4">
            <h3 className="card-title text-sm flex items-center gap-2">
              <Clock size={16} className="text-info" />
              Time Entries
            </h3>
            <div className="grid grid-cols-3 gap-4 mt-2">
              <div>
                <div className="text-lg font-bold">{totalHours.toFixed(1)}h</div>
                <div className="text-xs text-base-content/50">Total Hours</div>
              </div>
              <div>
                <div className="text-lg font-bold">{billableHours.toFixed(1)}h</div>
                <div className="text-xs text-base-content/50">Billable Hours</div>
              </div>
              <div>
                <div className="text-lg font-bold">{formatCurrency(totalTimeRevenue)}</div>
                <div className="text-xs text-base-content/50">Time Revenue</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Invoices Table */}
      <div className="card bg-base-200 shadow-sm">
        <div className="card-body p-4">
          <h3 className="card-title text-sm flex items-center gap-2">
            <Receipt size={16} className="text-primary" />
            Invoices
            <span className="badge badge-sm badge-ghost">{invoices.length}</span>
          </h3>

          {invoices.length === 0 ? (
            <div className="text-center py-8 text-base-content/50">
              <Receipt size={36} className="mx-auto mb-2 opacity-40" />
              <p className="text-sm">No invoices yet</p>
              <p className="text-xs mt-1">Add invoices in Airtable to track billing here</p>
            </div>
          ) : (
            <div className="overflow-x-auto mt-2">
              <table className="table table-sm">
                <thead>
                  <tr>
                    <th className="text-xs">Invoice #</th>
                    <th className="text-xs">Date</th>
                    <th className="text-xs">Due Date</th>
                    <th className="text-xs text-right">Amount Due</th>
                    <th className="text-xs text-right">Paid</th>
                    <th className="text-xs text-right">Balance</th>
                    <th className="text-xs">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {sortedInvoices.map((inv) => (
                    <tr key={inv.id}>
                      <td className="font-mono text-sm">{inv.invoiceNumber || '—'}</td>
                      <td className="text-sm">{formatDate(inv.invoiceDate)}</td>
                      <td className="text-sm">{formatDate(inv.dueDate)}</td>
                      <td className="text-sm text-right font-mono">{formatCurrencyFull(inv.amountDue)}</td>
                      <td className="text-sm text-right font-mono">{formatCurrencyFull(inv.amountPaid)}</td>
                      <td className="text-sm text-right font-mono font-medium">
                        {formatCurrencyFull(inv.amountDue - inv.amountPaid)}
                      </td>
                      <td>
                        <span className={`badge badge-xs ${invoiceStatusBadge(inv.status)}`}>
                          {inv.status || '—'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
                <tfoot>
                  <tr className="font-bold">
                    <td colSpan={3}>Totals</td>
                    <td className="text-right font-mono">{formatCurrencyFull(totalBilled)}</td>
                    <td className="text-right font-mono">{formatCurrencyFull(totalCollected)}</td>
                    <td className="text-right font-mono">{formatCurrencyFull(outstanding)}</td>
                    <td />
                  </tr>
                </tfoot>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Billing;

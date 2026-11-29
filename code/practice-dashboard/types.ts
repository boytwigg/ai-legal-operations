// Shared types for the practice dashboard

export interface CaseRecord {
  id: string;
  caseName: string;
  caseStage: string;
  caseType: string;
  matterType: string;
  status: string;
  clientName: string;
  nextCourtDate: string | null;
  nextDeadline: string | null;
  dateOpened: string | null;
  jurisdiction: string;
  courtCaseNumber: string;
}

export interface TaskRecord {
  id: string;
  taskName: string;
  status: string;
  priority: string;
  dueDate: string | null;
  description: string;
}

export interface DeadlineRecord {
  id: string;
  deadlineName: string;
  deadlineDate: string | null;
  deadlineType: string;
  status: string;
  reminderSchedule: string;
}

export interface CourtEventRecord {
  id: string;
  name: string;
  eventType: string;
  dateTime: string | null;
  location: string;
  prepStatus: string;
  status: string;
}

export interface InvoiceRecord {
  id: string;
  invoiceNumber: string;
  invoiceDate: string | null;
  dueDate: string | null;
  amountDue: number;
  amountPaid: number;
  status: string;
}

export interface TimeEntryRecord {
  id: string;
  entryDate: string | null;
  hours: number;
  hourlyRate: number;
  billable: boolean;
  billed: boolean;
  activityCode: string;
  amount: number;
}

export interface ContactRecord {
  id: string;
  contactName: string;
  contactType: string;
  email: string;
  phone: string;
}

export interface DashboardData {
  cases: CaseRecord[];
  tasks: TaskRecord[];
  deadlines: DeadlineRecord[];
  courtEvents: CourtEventRecord[];
  invoices: InvoiceRecord[];
  timeEntries: TimeEntryRecord[];
  contacts: ContactRecord[];
}

export type TabId = 'overview' | 'cases' | 'deadlines' | 'tasks' | 'billing';

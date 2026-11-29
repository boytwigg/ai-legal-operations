import type {
  CaseRecord,
  TaskRecord,
  DeadlineRecord,
  CourtEventRecord,
  InvoiceRecord,
  TimeEntryRecord,
  ContactRecord,
  DashboardData,
} from '../types';

const BASE_ID = 'app_REDACTED_01';
const TOOL = 'conn_REDACTED__remote_http_call';

interface AirtableResponse {
  status: number;
  body: {
    records: Array<{ id: string; fields: Record<string, unknown> }>;
    offset?: string;
  };
}

async function fetchTable(
  tableId: string,
  fields: string[],
  maxRecords = 100,
): Promise<Array<{ id: string; fields: Record<string, unknown> }>> {
  const params = new URLSearchParams();
  fields.forEach((f) => params.append('fields[]', f));
  params.set('maxRecords', String(maxRecords));

  const url = `https://api.airtable.com/v0/${BASE_ID}/${tableId}?${params.toString()}`;

  const result = (await window.tasklet.runTool(TOOL, {
    url,
    method: 'GET',
    action_pending: 'Loading data...',
    action_finished: 'Loaded',
    action_error: 'Failed to load',
  })) as AirtableResponse;

  if (!result || !result.body || !result.body.records) {
    return [];
  }
  return result.body.records;
}

function str(val: unknown): string {
  if (val == null) return '';
  return String(val);
}

function num(val: unknown): number {
  if (val == null) return 0;
  const n = Number(val);
  return isNaN(n) ? 0 : n;
}

function bool(val: unknown): boolean {
  return val === true || val === 1 || val === 'true';
}

export async function fetchCases(): Promise<CaseRecord[]> {
  const records = await fetchTable('tbl_REDACTED_01', [
    'Case Name', 'Case Stage', 'Case Type', 'Matter Type', 'Status',
    'Client Name', 'Next Court Date', 'Next Deadline', 'Date Opened',
    'Jurisdiction', 'Court Case Number',
  ]);
  return records.map((r) => ({
    id: r.id,
    caseName: str(r.fields['Case Name']),
    caseStage: str(r.fields['Case Stage']),
    caseType: str(r.fields['Case Type']),
    matterType: str(r.fields['Matter Type']),
    status: str(r.fields['Status']),
    clientName: str(r.fields['Client Name']),
    nextCourtDate: r.fields['Next Court Date'] ? str(r.fields['Next Court Date']) : null,
    nextDeadline: r.fields['Next Deadline'] ? str(r.fields['Next Deadline']) : null,
    dateOpened: r.fields['Date Opened'] ? str(r.fields['Date Opened']) : null,
    jurisdiction: str(r.fields['Jurisdiction']),
    courtCaseNumber: str(r.fields['Court Case Number']),
  }));
}

export async function fetchTasks(): Promise<TaskRecord[]> {
  const records = await fetchTable('tbl_REDACTED_24', [
    'Task Name', 'Status', 'Priority', 'Due Date', 'Description',
  ]);
  return records.map((r) => ({
    id: r.id,
    taskName: str(r.fields['Task Name']),
    status: str(r.fields['Status']),
    priority: str(r.fields['Priority']),
    dueDate: r.fields['Due Date'] ? str(r.fields['Due Date']) : null,
    description: str(r.fields['Description']),
  }));
}

export async function fetchDeadlines(): Promise<DeadlineRecord[]> {
  const records = await fetchTable('tbl_REDACTED_25', [
    'Deadline Name', 'Deadline Date', 'Deadline Type', 'Status', 'Reminder Schedule',
  ]);
  return records.map((r) => ({
    id: r.id,
    deadlineName: str(r.fields['Deadline Name']),
    deadlineDate: r.fields['Deadline Date'] ? str(r.fields['Deadline Date']) : null,
    deadlineType: str(r.fields['Deadline Type']),
    status: str(r.fields['Status']),
    reminderSchedule: str(r.fields['Reminder Schedule']),
  }));
}

export async function fetchCourtEvents(): Promise<CourtEventRecord[]> {
  const records = await fetchTable('tbl_REDACTED_26', [
    'Name', 'Event Type', 'Date/Time', 'Location', 'Prep Status', 'Status',
  ]);
  return records.map((r) => ({
    id: r.id,
    name: str(r.fields['Name']),
    eventType: str(r.fields['Event Type']),
    dateTime: r.fields['Date/Time'] ? str(r.fields['Date/Time']) : null,
    location: str(r.fields['Location']),
    prepStatus: str(r.fields['Prep Status']),
    status: str(r.fields['Status']),
  }));
}

export async function fetchInvoices(): Promise<InvoiceRecord[]> {
  const records = await fetchTable('tbl_REDACTED_27', [
    'Invoice Number', 'Invoice Date', 'Due Date', 'Amount Due', 'Amount Paid', 'Status',
  ]);
  return records.map((r) => ({
    id: r.id,
    invoiceNumber: str(r.fields['Invoice Number']),
    invoiceDate: r.fields['Invoice Date'] ? str(r.fields['Invoice Date']) : null,
    dueDate: r.fields['Due Date'] ? str(r.fields['Due Date']) : null,
    amountDue: num(r.fields['Amount Due']),
    amountPaid: num(r.fields['Amount Paid']),
    status: str(r.fields['Status']),
  }));
}

export async function fetchTimeEntries(): Promise<TimeEntryRecord[]> {
  const records = await fetchTable('tbl_REDACTED_28', [
    'Entry Date', 'Hours', 'Hourly Rate', 'Billable', 'Billed', 'Activity Code', 'Amount',
  ]);
  return records.map((r) => ({
    id: r.id,
    entryDate: r.fields['Entry Date'] ? str(r.fields['Entry Date']) : null,
    hours: num(r.fields['Hours']),
    hourlyRate: num(r.fields['Hourly Rate']),
    billable: bool(r.fields['Billable']),
    billed: bool(r.fields['Billed']),
    activityCode: str(r.fields['Activity Code']),
    amount: num(r.fields['Amount']),
  }));
}

export async function fetchContacts(): Promise<ContactRecord[]> {
  const records = await fetchTable('tbl_REDACTED_02', [
    'Contact Name', 'Contact Type', 'Email', 'Phone Number',
  ]);
  return records.map((r) => ({
    id: r.id,
    contactName: str(r.fields['Contact Name']),
    contactType: str(r.fields['Contact Type']),
    email: str(r.fields['Email']),
    phone: str(r.fields['Phone Number']),
  }));
}

export async function fetchAllData(): Promise<DashboardData> {
  const [cases, tasks, deadlines, courtEvents, invoices, timeEntries, contacts] =
    await Promise.all([
      fetchCases(),
      fetchTasks(),
      fetchDeadlines(),
      fetchCourtEvents(),
      fetchInvoices(),
      fetchTimeEntries(),
      fetchContacts(),
    ]);
  return { cases, tasks, deadlines, courtEvents, invoices, timeEntries, contacts };
}

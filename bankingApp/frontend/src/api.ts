////API LAYER
////Every call the frontend makes to the Python backend lives here.
////The backend (FastAPI, backend/fast.py) exposes these routes,
////each one wrapping the matching function in backend/databases/ingestDB.py.

/// <reference types="vite/client" />

//Defaults to the local FastAPI server; set VITE_API_BASE to point somewhere else
export const API_BASE: string = import.meta.env.VITE_API_BASE ?? "http://localhost:8000";


export type IngestRow = {
  id: number;
  date: string;
  CCard: string;
  amount: number;
  payment: number;
  total: number;
  CLimit: number;
  utilization: number;
  desc: string | null;
};

export type CardRow = {
  CCard: string;
  total: number;
  CLimit: number;
  utilization: number;
};

export type CardSpending = { CCard: string; amount: number };
export type DaySpending = { date: string; amount: number };


async function request<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const res = await fetch(API_BASE + path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });

  if (!res.ok) {
    //FastAPI sends errors as {"detail": "..."}
    const text = await res.text();
    let detail = text;
    try { detail = JSON.parse(text).detail ?? text; } catch { /* not JSON */ }
    throw new Error(typeof detail === "string" && detail ? detail : `${method} ${path} failed (${res.status})`);
  }

  return res.status === 204 ? (undefined as T) : res.json();
}


////READS
//printTable()
export const getRows = () => request<IngestRow[]>("/rows");

//latestCardData()
export const getCards = () => request<CardRow[]>("/cards");

//spendingPerCard()
export const getSpendingPerCard = () => request<CardSpending[]>("/spending/per-card");

//chartData(date1, date2)
export const getSpendingRange = (start: string, end: string) =>
  request<DaySpending[]>(`/spending/range?start=${start}&end=${end}`);


////WRITES
//todaySpending(day, amount, card_name, desc)
export const addSpending = (body: { date: string; amount: number; card_name: string; desc: string }) =>
  request<void>("/spending", "POST", body);

//cardPaymentsUpdate(day, payment, card_name)
export const addPayment = (body: { date: string; payment: number; card_name: string }) =>
  request<void>("/payments", "POST", body);

//intake(name, limit) + initTable(...)
export const addCard = (body: { date: string; card_name: string; debt: number; credit_limit: number; desc: string }) =>
  request<void>("/cards", "POST", body);

//modifyExpensesFunc / modifyDateTable / modifyDescTable (only the fields sent get updated)
export const modifyRow = (row_id: number, body: { amount?: number; date?: string; desc?: string }) =>
  request<void>(`/rows/${row_id}`, "PATCH", body);

//modifyLimitTable(card_name, new_limit)
export const modifyLimit = (card_name: string, credit_limit: number) =>
  request<void>(`/cards/${encodeURIComponent(card_name)}/limit`, "PATCH", { credit_limit });


////DELETES
//removeTable(row_id)
export const deleteRow = (row_id: number) => request<void>(`/rows/${row_id}`, "DELETE");

//removeAllRows()
export const deleteAllRows = () => request<void>("/rows", "DELETE");

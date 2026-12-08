import { StrictMode, useEffect, useState, type FormEvent, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import {
  Bar, BarChart, CartesianGrid, Cell, Line, LineChart, Pie, PieChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import * as api from "./api";
import type { CardRow, IngestRow } from "./api";


////HELPERS
//Local date as YYYY-MM-DD (toISOString() is UTC, which is already "tomorrow" on a US evening)
const todayStr = () => new Date().toLocaleDateString("en-CA");
const money = (n: number | null | undefined) => `$${(n ?? 0).toFixed(2)}`;

//Card colors follow the card (sorted by name), never its rank in a chart
const SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
const cardColor = (names: string[], name: string) =>
  SERIES[[...names].sort().indexOf(name) % SERIES.length];

const axisProps = { stroke: "var(--axis)", tick: { fill: "var(--ink-2)", fontSize: 12 } };
const tooltipStyle = {
  contentStyle: { background: "var(--surface)", border: "1px solid var(--line)", borderRadius: 8, fontSize: 13 },
  labelStyle: { color: "var(--ink)" },
  itemStyle: { color: "var(--ink)" },
};


type Status = { kind: "ok" | "err"; text: string } | null;

function Message({ status }: { status: Status }) {
  if (!status) return null;
  return <div className={`msg ${status.kind}`}>{status.text}</div>;
}

//Runs an async action and turns success/failure into a Status message
function useAction() {
  const [status, setStatus] = useState<Status>(null);
  const [busy, setBusy] = useState(false);

  const run = async (fn: () => Promise<unknown>, okText: string) => {
    setBusy(true);
    setStatus(null);
    try {
      await fn();
      setStatus({ kind: "ok", text: okText });
    } catch (e) {
      setStatus({ kind: "err", text: errText(e) });
    } finally {
      setBusy(false);
    }
  };

  return { status, setStatus, busy, run };
}

const errText = (e: unknown) =>
  e instanceof TypeError
    ? `Can't reach the backend at ${api.API_BASE}. Is the Python API running?`
    : String(e instanceof Error ? e.message : e);


//Loads data on mount; reload() fetches again after a write
function useLoad<T>(fn: () => Promise<T>, initial: T) {
  const [data, setData] = useState<T>(initial);
  const [error, setError] = useState<string | null>(null);

  const reload = () => {
    fn().then((d) => { setData(d); setError(null); }).catch((e) => setError(errText(e)));
  };

  useEffect(reload, []);
  return { data, error, reload };
}


function Field({ label, children }: { label: string; children: ReactNode }) {
  return <label>{label}{children}</label>;
}

function CardSelect({ cards, value, onChange }: { cards: CardRow[]; value: string; onChange: (v: string) => void }) {
  return (
    <select value={value} onChange={(e) => onChange(e.target.value)} required>
      <option value="" disabled>Select a card</option>
      {cards.map((c) => (
        <option key={c.CCard} value={c.CCard}>
          {c.CCard} ({money(c.total)} / {money(c.CLimit)})
        </option>
      ))}
    </select>
  );
}


////TABLE OF INGEST ROWS
//action: optional extra cell at the end of each row (e.g. a delete button)
function RowsTable({ rows, limit, action }: { rows: IngestRow[]; limit?: number; action?: (r: IngestRow) => ReactNode }) {
  const shown = limit ? rows.slice(0, limit) : rows;
  if (!rows.length) return <p className="muted">No rows yet.</p>;

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>ID</th><th>Date</th><th>Card</th><th>Description</th>
            <th>Spent</th><th>Payment</th><th>Total Debt</th><th>Limit</th><th>Utilization</th>
            {action && <th />}
          </tr>
        </thead>
        <tbody>
          {shown.map((r) => (
            <tr key={r.id}>
              <td className="n">{r.id}</td>
              <td>{r.date}</td>
              <td>{r.CCard}</td>
              <td>{r.desc ?? ""}</td>
              <td className="n">{money(r.amount)}</td>
              <td className="n">{money(r.payment)}</td>
              <td className="n">{money(r.total)}</td>
              <td className="n">{money(r.CLimit)}</td>
              <td className="n">{(r.utilization ?? 0).toFixed(2)}%</td>
              {action && <td>{action(r)}</td>}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}


////OPTION 0: DATABASE MODIFICATIONS
function DatabaseView() {
  const rows = useLoad(api.getRows, []);
  const { status, busy, run } = useAction();

  //Row waiting on its confirmation, and how far "delete all" has gotten (0 = not asked, 1 = first ask, 2 = second ask)
  const [pendingId, setPendingId] = useState<number | null>(null);
  const [allStep, setAllStep] = useState<0 | 1 | 2>(0);
  const count = rows.data.length;

  const deleteRow = (id: number) => {
    setPendingId(null);
    run(async () => {
      await api.deleteRow(id);
      rows.reload();
    }, `Row ${id} deleted.`);
  };

  const deleteAll = () => {
    setAllStep(0);
    run(async () => {
      await api.deleteAllRows();
      rows.reload();
    }, `All ${count} rows deleted.`);
  };

  const rowAction = (r: IngestRow) =>
    pendingId === r.id ? (
      <span className="confirm">
        Delete?
        <button className="ghost" onClick={() => setPendingId(null)}>No</button>
        <button className="danger small" disabled={busy} onClick={() => deleteRow(r.id)}>Yes</button>
      </span>
    ) : (
      <button className="ghost" disabled={busy} onClick={() => setPendingId(r.id)}>Delete</button>
    );

  return (
    <>
      <Message status={status ?? (rows.error ? { kind: "err", text: rows.error } : null)} />
      <div className="card">
        {allStep === 0 && (
          <button className="danger" disabled={busy || !count} onClick={() => setAllStep(1)}>Delete all rows</button>
        )}
        {allStep === 1 && (
          <div className="confirm">
            Delete all {count} rows?
            <button className="ghost" onClick={() => setAllStep(0)}>Cancel</button>
            <button className="danger" onClick={() => setAllStep(2)}>Yes, delete all</button>
          </div>
        )}
        {allStep === 2 && (
          <div className="confirm">
            Are you sure? Every row will be gone and this can't be undone.
            <button className="ghost" onClick={() => setAllStep(0)}>Cancel</button>
            <button className="danger" disabled={busy} onClick={deleteAll}>Delete everything</button>
          </div>
        )}
      </div>
      <div className="card"><RowsTable rows={rows.data} action={rowAction} /></div>
    </>
  );
}


////OPTION 1: CARD SPENDING
function SpendingView() {
  const cards = useLoad(api.getCards, []);
  const rows = useLoad(api.getRows, []);
  const { status, busy, run } = useAction();

  const [amount, setAmount] = useState("");
  const [card, setCard] = useState("");
  const [desc, setDesc] = useState("");
  const [day, setDay] = useState(todayStr());

  const submit = (e: FormEvent) => {
    e.preventDefault();
    run(async () => {
      await api.addSpending({ date: day, amount: Number(amount), card_name: card, desc });
      setAmount(""); setDesc("");
      cards.reload(); rows.reload();
    }, `Added ${money(Number(amount))} on ${card}.`);
  };

  return (
    <>
      <Message status={status ?? (cards.error ? { kind: "err", text: cards.error } : null)} />
      <div className="card">
        <form onSubmit={submit}>
          <Field label="Amount spent ($)">
            <input type="number" step="0.01" min="0" value={amount} onChange={(e) => setAmount(e.target.value)} required />
          </Field>
          <Field label="Card"><CardSelect cards={cards.data} value={card} onChange={setCard} /></Field>
          <Field label="Description">
            <input list="desc-options" value={desc} onChange={(e) => setDesc(e.target.value)} placeholder="Food / Entertainment / Misc" />
          </Field>
          <Field label="Date"><input type="date" value={day} onChange={(e) => setDay(e.target.value)} required /></Field>
          <button className="primary" disabled={busy}>Add spending</button>
        </form>
        <datalist id="desc-options">
          <option value="Food" /><option value="Entertainment" /><option value="Misc" />
        </datalist>
      </div>
      <div className="card"><h3>Latest rows</h3><RowsTable rows={rows.data} limit={10} /></div>
    </>
  );
}


////OPTION 2: CARD PAYMENTS
function PaymentsView() {
  const cards = useLoad(api.getCards, []);
  const rows = useLoad(api.getRows, []);
  const { status, busy, run } = useAction();

  const [payment, setPayment] = useState("");
  const [card, setCard] = useState("");
  const [day, setDay] = useState(todayStr());

  const submit = (e: FormEvent) => {
    e.preventDefault();
    run(async () => {
      await api.addPayment({ date: day, payment: Number(payment), card_name: card });
      setPayment("");
      cards.reload(); rows.reload();
    }, `Paid ${money(Number(payment))} toward ${card}.`);
  };

  return (
    <>
      <Message status={status ?? (cards.error ? { kind: "err", text: cards.error } : null)} />
      <div className="card">
        <form onSubmit={submit}>
          <Field label="Amount paid off ($)">
            <input type="number" step="0.01" min="0" value={payment} onChange={(e) => setPayment(e.target.value)} required />
          </Field>
          <Field label="Card"><CardSelect cards={cards.data} value={card} onChange={setCard} /></Field>
          <Field label="Date"><input type="date" value={day} onChange={(e) => setDay(e.target.value)} required /></Field>
          <button className="primary" disabled={busy}>Record payment</button>
        </form>
      </div>
      <div className="card"><h3>Latest rows</h3><RowsTable rows={rows.data} limit={10} /></div>
    </>
  );
}


////OPTION 3: CARD MODIFICATION
const MOD_MODES = ["Expense", "Date", "Date & Expense", "Description", "Limit"] as const;
type ModMode = (typeof MOD_MODES)[number];

function ModificationView() {
  const cards = useLoad(api.getCards, []);
  const rows = useLoad(api.getRows, []);
  const { status, busy, run } = useAction();

  const [mode, setMode] = useState<ModMode>("Expense");
  const [rowId, setRowId] = useState("");
  const [amount, setAmount] = useState("");
  const [day, setDay] = useState(todayStr());
  const [desc, setDesc] = useState("");
  const [card, setCard] = useState("");
  const [limit, setLimit] = useState("");

  const needsAmount = mode === "Expense" || mode === "Date & Expense";
  const needsDate = mode === "Date" || mode === "Date & Expense";

  const submit = (e: FormEvent) => {
    e.preventDefault();

    if (mode === "Limit") {
      run(async () => {
        await api.modifyLimit(card, Number(limit));
        cards.reload(); rows.reload();
      }, `${card} limit updated to ${money(Number(limit))}.`);
      return;
    }

    const body: { amount?: number; date?: string; desc?: string } = {};
    if (needsAmount) body.amount = Number(amount);
    if (needsDate) body.date = day;
    if (mode === "Description") body.desc = desc;

    run(async () => {
      await api.modifyRow(Number(rowId), body);
      rows.reload(); cards.reload();
    }, `Row ${rowId} updated.`);
  };

  return (
    <>
      <Message status={status ?? (rows.error ? { kind: "err", text: rows.error } : null)} />
      <div className="card">
        <div className="tabs">
          {MOD_MODES.map((m) => (
            <button key={m} className={`tab ${m === mode ? "active" : ""}`} onClick={() => setMode(m)}>{m}</button>
          ))}
        </div>

        <form onSubmit={submit}>
          {mode === "Limit" ? (
            <>
              <Field label="Card"><CardSelect cards={cards.data} value={card} onChange={setCard} /></Field>
              <Field label="New credit limit ($)">
                <input type="number" step="0.01" min="0" value={limit} onChange={(e) => setLimit(e.target.value)} required />
              </Field>
            </>
          ) : (
            <>
              <Field label="Row">
                <select value={rowId} onChange={(e) => setRowId(e.target.value)} required>
                  <option value="" disabled>Select a row</option>
                  {rows.data.map((r) => (
                    <option key={r.id} value={r.id}>#{r.id} · {r.date} · {r.CCard} · {money(r.amount)}</option>
                  ))}
                </select>
              </Field>
              {needsAmount && (
                <Field label="New amount ($)">
                  <input type="number" step="0.01" min="0" value={amount} onChange={(e) => setAmount(e.target.value)} required />
                </Field>
              )}
              {needsDate && (
                <Field label="New date"><input type="date" value={day} onChange={(e) => setDay(e.target.value)} required /></Field>
              )}
              {mode === "Description" && (
                <Field label="New description">
                  <input list="desc-options" value={desc} onChange={(e) => setDesc(e.target.value)} required />
                </Field>
              )}
            </>
          )}
          <button className="primary" disabled={busy}>Update</button>
        </form>
        <datalist id="desc-options">
          <option value="Food" /><option value="Entertainment" /><option value="Misc" />
        </datalist>
      </div>
      <div className="card"><RowsTable rows={rows.data} /></div>
    </>
  );
}


////OPTION 4: NEW CREDIT CARD
function NewCardView() {
  const rows = useLoad(api.getRows, []);
  const { status, busy, run } = useAction();

  const [name, setName] = useState("");
  const [debt, setDebt] = useState("");
  const [limit, setLimit] = useState("");
  const [desc, setDesc] = useState("");

  const util = Number(limit) > 0 ? ((Number(debt) / Number(limit)) * 100).toFixed(2) : "0.00";

  const submit = (e: FormEvent) => {
    e.preventDefault();
    run(async () => {
      await api.addCard({ date: todayStr(), card_name: name, debt: Number(debt), credit_limit: Number(limit), desc });
      setName(""); setDebt(""); setLimit(""); setDesc("");
      rows.reload();
    }, `Card ${name} added at ${util}% utilization.`);
  };

  return (
    <>
      <Message status={status} />
      <div className="card">
        <form onSubmit={submit}>
          <Field label="Card name"><input value={name} onChange={(e) => setName(e.target.value)} required /></Field>
          <Field label="Current debt ($)">
            <input type="number" step="0.01" min="0" value={debt} onChange={(e) => setDebt(e.target.value)} required />
          </Field>
          <Field label="Credit limit ($)">
            <input type="number" step="0.01" min="0.01" value={limit} onChange={(e) => setLimit(e.target.value)} required />
          </Field>
          <Field label="Description"><input value={desc} onChange={(e) => setDesc(e.target.value)} /></Field>
          <button className="primary" disabled={busy}>Add card</button>
        </form>
        <p className="muted">Utilization: {util}%</p>
      </div>
      <div className="card"><h3>Latest rows</h3><RowsTable rows={rows.data} limit={10} /></div>
    </>
  );
}


////OPTION 5: VISUALIZATIONS
const VIZ_MODES = ["Total Spending", "Spending Between Dates", "Debt", "Utilization"] as const;
type VizMode = (typeof VIZ_MODES)[number];

function VisualizationView() {
  const [mode, setMode] = useState<VizMode>("Total Spending");

  return (
    <>
      <div className="tabs">
        {VIZ_MODES.map((m) => (
          <button key={m} className={`tab ${m === mode ? "active" : ""}`} onClick={() => setMode(m)}>{m}</button>
        ))}
      </div>
      {mode === "Total Spending" && <TotalSpendingChart />}
      {mode === "Spending Between Dates" && <DateRangeChart />}
      {mode === "Debt" && <DebtChart />}
      {mode === "Utilization" && <UtilizationChart />}
    </>
  );
}

//Bar chart with one bar per card
function CardBars({ data, unit, title }: { data: { name: string; value: number }[]; unit: "$" | "%"; title: string }) {
  const names = data.map((d) => d.name);
  const fmt = (v: number) => (unit === "$" ? money(v) : `${v.toFixed(2)}%`);

  return (
    <div className="card">
      <h3>{title}</h3>
      <ResponsiveContainer width="100%" height={340}>
        <BarChart data={data} margin={{ top: 10, right: 10, left: 10, bottom: 0 }}>
          <CartesianGrid vertical={false} stroke="var(--line)" />
          <XAxis dataKey="name" {...axisProps} />
          <YAxis {...axisProps} tickFormatter={(v) => (unit === "$" ? `$${v}` : `${v}%`)} />
          <Tooltip {...tooltipStyle} cursor={{ fill: "var(--line)", opacity: 0.4 }} formatter={(v) => fmt(Number(v))} />
          <Bar dataKey="value" name={title} radius={[4, 4, 0, 0]} maxBarSize={56}>
            {data.map((d) => <Cell key={d.name} fill={cardColor(names, d.name)} />)}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
      <SummaryTable rows={data.map((d) => [d.name, fmt(d.value)])} head={["Card", title]} />
    </div>
  );
}

function SummaryTable({ head, rows }: { head: string[]; rows: string[][] }) {
  return (
    <table style={{ marginTop: 12 }}>
      <thead><tr>{head.map((h) => <th key={h}>{h}</th>)}</tr></thead>
      <tbody>{rows.map((r) => <tr key={r[0]}>{r.map((c, i) => <td key={i} className={i ? "n" : ""}>{c}</td>)}</tr>)}</tbody>
    </table>
  );
}

function TotalSpendingChart() {
  const { data, error } = useLoad(api.getSpendingPerCard, []);
  if (error) return <Message status={{ kind: "err", text: error }} />;

  return <CardBars title="Total spending per card" unit="$" data={data.map((r) => ({ name: r.CCard, value: r.amount }))} />;
}

function UtilizationChart() {
  const { data, error } = useLoad(api.getCards, []);
  if (error) return <Message status={{ kind: "err", text: error }} />;

  return <CardBars title="Utilization per card" unit="%" data={data.map((r) => ({ name: r.CCard, value: r.utilization ?? 0 }))} />;
}

function DebtChart() {
  const { data, error } = useLoad(api.getCards, []);
  if (error) return <Message status={{ kind: "err", text: error }} />;

  //Pie can only show cards that still carry debt
  const names = data.map((r) => r.CCard);
  const debt = data.filter((r) => r.total > 0).map((r) => ({ name: r.CCard, value: r.total }));
  const totalDebt = debt.reduce((s, d) => s + d.value, 0);

  if (!debt.length) return <div className="card"><p className="muted">No debt!</p></div>;

  return (
    <div className="card">
      <h3>Debt distribution · {money(totalDebt)} total</h3>
      <ResponsiveContainer width="100%" height={340}>
        <PieChart>
          <Tooltip {...tooltipStyle} formatter={(v) => money(Number(v))} />
          <Pie data={debt} dataKey="value" nameKey="name" innerRadius="55%" outerRadius="85%"
               paddingAngle={1} stroke="var(--surface)" strokeWidth={2}
               label={({ name, percent }) => `${name} ${((percent ?? 0) * 100).toFixed(1)}%`}>
            {debt.map((d) => <Cell key={d.name} fill={cardColor(names, d.name)} />)}
          </Pie>
        </PieChart>
      </ResponsiveContainer>
      <div className="legend">
        {debt.map((d) => <span key={d.name}><i style={{ background: cardColor(names, d.name) }} />{d.name}</span>)}
      </div>
      <SummaryTable head={["Card", "Total debt"]} rows={debt.map((d) => [d.name, money(d.value)])} />
    </div>
  );
}

function DateRangeChart() {
  const [start, setStart] = useState("");
  const [end, setEnd] = useState(todayStr());
  const [data, setData] = useState<{ date: string; amount: number }[] | null>(null);
  const [range, setRange] = useState<[string, string] | null>(null);
  const { status, setStatus, busy, run } = useAction();

  const submit = (e: FormEvent) => {
    e.preventDefault();
    //Same as the CLI: whichever date is earlier becomes the start
    const [lo, hi] = [start, end].sort();
    run(async () => {
      setData(await api.getSpendingRange(lo, hi));
      setRange([lo, hi]);
      setStatus(null);
    }, "");
  };

  const days = range ? Math.round((Date.parse(range[1]) - Date.parse(range[0])) / 86_400_000) : 0;
  const total = (data ?? []).reduce((s, d) => s + d.amount, 0);

  return (
    <>
      <Message status={status?.text ? status : null} />
      <div className="card">
        <form onSubmit={submit}>
          <Field label="First date"><input type="date" value={start} onChange={(e) => setStart(e.target.value)} required /></Field>
          <Field label="Second date"><input type="date" value={end} onChange={(e) => setEnd(e.target.value)} required /></Field>
          <button className="primary" disabled={busy}>Show spending</button>
        </form>
      </div>

      {data && range && (
        <div className="card">
          <h3>Spending between {range[0]} and {range[1]}</h3>
          <p className="muted">{days} days · {money(total)} spent</p>
          {/* Every day in the range comes back (0 if nothing was spent) */}
          {total === 0 ? (
            <p className="muted">No spending recorded between those dates!</p>
          ) : (
            <ResponsiveContainer width="100%" height={340}>
              <LineChart data={data} margin={{ top: 10, right: 20, left: 10, bottom: 0 }}>
                <CartesianGrid vertical={false} stroke="var(--line)" />
                <XAxis dataKey="date" {...axisProps} />
                <YAxis {...axisProps} tickFormatter={(v) => `$${v}`} />
                <Tooltip {...tooltipStyle} cursor={{ stroke: "var(--axis)" }} formatter={(v) => money(Number(v))} />
                <Line type="monotone" dataKey="amount" name="Spent" stroke="var(--accent)" strokeWidth={2}
                      dot={{ r: 4, fill: "var(--accent)", stroke: "var(--surface)", strokeWidth: 2 }} activeDot={{ r: 6 }} />
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>
      )}
    </>
  );
}


////OPTION 6: SUBSCRIPTIONS (mirrors backend/subscriptions.py)
const SAMPLE_SUBS = [
  { name: "streaming", cost: 15.49 }, { name: "music", cost: 10.99 },
  { name: "gym", cost: 25 }, { name: "cloud storage", cost: 2.99 },
];

function SubscriptionsView({ bank }: { bank: number }) {
  const [mode, setMode] = useState<"sample" | "custom">("sample");
  const [custom, setCustom] = useState<{ name: string; cost: number }[]>([]);
  const [name, setName] = useState("");
  const [cost, setCost] = useState("");

  const subs = [...(mode === "sample" ? SAMPLE_SUBS : custom)].sort((a, b) => b.cost - a.cost);
  const totalCost = subs.reduce((s, x) => s + x.cost, 0);

  const add = (e: FormEvent) => {
    e.preventDefault();
    setCustom([...custom, { name, cost: Number(cost) }]);
    setName(""); setCost("");
  };

  return (
    <>
      <div className="tabs">
        <button className={`tab ${mode === "sample" ? "active" : ""}`} onClick={() => setMode("sample")}>Sample Subscriptions</button>
        <button className={`tab ${mode === "custom" ? "active" : ""}`} onClick={() => setMode("custom")}>Input Subscriptions</button>
      </div>

      {mode === "custom" && (
        <div className="card">
          <form onSubmit={add}>
            <Field label="Subscription name"><input value={name} onChange={(e) => setName(e.target.value)} required /></Field>
            <Field label="Monthly cost ($)">
              <input type="number" step="0.01" min="0" value={cost} onChange={(e) => setCost(e.target.value)} required />
            </Field>
            <button className="primary">Add</button>
          </form>
        </div>
      )}

      <div className="tiles" style={{ marginBottom: 20 }}>
        <Tile k="Bank account" v={money(bank)} />
        <Tile k="Subscriptions total" v={money(totalCost)} />
        <Tile k="After subscriptions" v={money(bank - totalCost)} />
      </div>

      <div className="card">
        {!subs.length ? <p className="muted">No subscriptions!</p> : (
          <table>
            <thead><tr><th>#</th><th>Subscription</th><th>Cost</th><th></th></tr></thead>
            <tbody>
              {subs.map((s, i) => (
                <tr key={s.name + i}>
                  <td className="n">{i + 1}</td>
                  <td>{s.name}</td>
                  <td className="n">{money(s.cost)}</td>
                  <td>{mode === "custom" && (
                    <button className="ghost" onClick={() => setCustom(custom.filter((c) => c !== s))}>Remove</button>
                  )}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}

function Tile({ k, v }: { k: string; v: string }) {
  return <div className="tile"><div className="k">{k}</div><div className="v">{v}</div></div>;
}


////OPTION 7: FINANCIAL STATE (mirrors backend/functions_folder/stateFunctions.py)
function FinancialStateView({ bank }: { bank: number }) {
  const { data: cards, error } = useLoad(api.getCards, []);
  const [target, setTarget] = useState(false);

  const cardDebt = cards.reduce((s, c) => s + (c.total > 0 ? c.total : 0), 0);

  let state: string;
  let parts: [string, number][];

  if (cardDebt > 0) {
    state = "Debt";
    const debtPayment = Math.min(bank * 0.7, cardDebt); //never pay more than what is owed
    parts = [
      ["Pay toward debt", debtPayment],
      ["Debt left after payment", cardDebt - debtPayment],
      ["Pleasure", bank * 0.15],
      ["Savings", bank * 0.15],
    ];
  } else if (bank < 100) {
    state = "Savings";
    parts = [["Savings", bank * 0.4], ["Pleasure", bank * 0.1], ["Into the bank", bank * 0.5]];
  } else if (target) {
    state = "Target";
    parts = [["Savings", bank * 0.4], ["Pleasure", bank * 0.2], ["Toward target", bank * 0.4]];
  } else {
    state = "Normal";
    parts = [["Savings", bank * 0.5], ["Pleasure", bank * 0.25], ["Leftover", bank * 0.25]];
  }

  return (
    <>
      <Message status={error ? { kind: "err", text: error } : null} />
      <div className="tiles" style={{ marginBottom: 20 }}>
        <Tile k="Bank account" v={money(bank)} />
        <Tile k="Total card debt" v={money(cardDebt)} />
        <Tile k="Current state" v={state} />
      </div>

      {cardDebt === 0 && bank >= 100 && (
        <div className="card">
          <label style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
            <input type="checkbox" checked={target} onChange={(e) => setTarget(e.target.checked)} />
            Saving up for a target?
          </label>
        </div>
      )}

      <div className="card">
        <h3>{state} state plan</h3>
        <div className="tiles">
          {parts.map(([k, v]) => <Tile key={k} k={k} v={money(v)} />)}
        </div>
      </div>
    </>
  );
}


////APP + SIDEBAR
const OPTIONS = [
  { title: "Database Modifications", sub: "Every transaction row, newest first. Delete one row or all of them." },
  { title: "Card Spending Updates", sub: "Log a purchase on one of your cards." },
  { title: "Card Payment Updates", sub: "Record a payment toward a card." },
  { title: "Card Modification", sub: "Fix an expense, date, description, or credit limit." },
  { title: "New Credit Card", sub: "Add a card with its current debt and limit." },
  { title: "Visualizations", sub: "Spending, debt, and utilization charts." },
  { title: "Subscriptions", sub: "What your subscriptions cost and what's left after." },
  { title: "Financial State", sub: "How to split your bank balance right now." },
];

function App() {
  const [option, setOption] = useState(0);
  const [bankInput, setBankInput] = useState(() => localStorage.getItem("bank_acc") ?? "");
  const bank = Number(bankInput) || 0;

  useEffect(() => { localStorage.setItem("bank_acc", bankInput); }, [bankInput]);

  const views = [
    <DatabaseView />, <SpendingView />, <PaymentsView />, <ModificationView />, <NewCardView />,
    <VisualizationView />, <SubscriptionsView bank={bank} />, <FinancialStateView bank={bank} />,
  ];

  return (
    <div className="layout">
      <nav className="sidebar">
        <h1>Banking App</h1>
        <label className="bank">
          Bank account total ($)
          <input type="number" step="0.01" value={bankInput} onChange={(e) => setBankInput(e.target.value)} placeholder="0.00" />
        </label>
        {OPTIONS.map((o, i) => (
          <button key={o.title} className={`option ${i === option ? "active" : ""}`} onClick={() => setOption(i)}>
            <span className="num">{i}</span>{o.title}
          </button>
        ))}
      </nav>

      <main className="main">
        <h2>{OPTIONS[option].title}</h2>
        <p className="sub">{OPTIONS[option].sub}</p>
        {/* key resets each view's state when switching options */}
        <div key={option}>{views[option]}</div>
      </main>
    </div>
  );
}


createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);

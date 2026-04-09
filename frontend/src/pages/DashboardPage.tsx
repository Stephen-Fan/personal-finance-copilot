import { useEffect, useState } from "react";

import { fetchAccounts, fetchTransactions } from "../lib/api";

export function DashboardPage() {
  const [accounts, setAccounts] = useState<any[]>([]);
  const [transactions, setTransactions] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([fetchAccounts(), fetchTransactions(8)])
      .then(([accountRows, transactionRows]) => {
        setAccounts(accountRows);
        setTransactions(transactionRows);
      })
      .catch((loadError) => {
        setError(loadError instanceof Error ? loadError.message : "Dashboard failed to load");
      });
  }, []);

  return (
    <div className="space-y-6">
      <section className="grid gap-4 md:grid-cols-3">
        <article className="panel p-5">
          <p className="text-sm uppercase tracking-[0.3em] text-coral">Accounts</p>
          <p className="mt-3 font-display text-4xl font-bold">{accounts.length}</p>
          <p className="mt-2 text-sm text-slate/70">Connected checking, savings, and credit resources.</p>
        </article>
        <article className="panel p-5">
          <p className="text-sm uppercase tracking-[0.3em] text-coral">Recent Transactions</p>
          <p className="mt-3 font-display text-4xl font-bold">{transactions.length}</p>
          <p className="mt-2 text-sm text-slate/70">Latest rows available for summary and retrieval.</p>
        </article>
        <article className="panel p-5">
          <p className="text-sm uppercase tracking-[0.3em] text-coral">Status</p>
          <p className="mt-3 text-lg font-semibold">{error ? "Connection issue" : "Ready for demo"}</p>
          <p className="mt-2 text-sm text-slate/70">
            {error ?? "Backend data is reachable. Use the query or chat pages to inspect grounded answers."}
          </p>
        </article>
      </section>

      <section className="grid gap-6 lg:grid-cols-2">
        <article className="panel p-6">
          <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal">Accounts</p>
          <div className="mt-4 space-y-3">
            {accounts.map((account) => (
              <div key={account.id} className="rounded-3xl bg-sand p-4">
                <p className="font-semibold">{account.institution_name}</p>
                <p className="text-sm text-slate/70">
                  {account.account_type} • ending {account.account_last4 ?? "n/a"} • {account.status}
                </p>
              </div>
            ))}
          </div>
        </article>

        <article className="panel p-6">
          <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal">Recent Activity</p>
          <div className="mt-4 space-y-3">
            {transactions.map((transaction) => (
              <div key={transaction.id} className="rounded-3xl bg-sand p-4">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <p className="font-semibold">{transaction.merchant_name ?? "Unknown merchant"}</p>
                    <p className="text-sm text-slate/70">{transaction.category ?? "uncategorized"}</p>
                  </div>
                  <p className="font-semibold">
                    {transaction.direction === "income" ? "+" : "-"}${Number(transaction.amount).toFixed(2)}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </article>
      </section>
    </div>
  );
}

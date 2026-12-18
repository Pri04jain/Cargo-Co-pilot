/**
 * Metrics page — tenant-wide aggregates from the backend metrics endpoint,
 * plus field-quality stats computed over the most recently uploaded documents.
 *
 * Counts come from /api/v1/metrics (SQL aggregates over the whole tenant), so
 * totals always agree regardless of how many documents a single list page
 * returns. Averages are computed over the latest documents fetch and are
 * labelled as such.
 */
import { useQuery } from "@tanstack/react-query";
import { BarChart3, CheckCircle, DollarSign, FileText, TrendingUp } from "lucide-react";
import { api } from "../lib/api";
import type { Document, DocumentListResponse } from "../types";

type MetricsResponse = {
  total_documents: number;
  processed_documents: number;
  by_status: Record<string, number>;
  by_doc_type: Record<string, number>;
  validation: {
    failed_checks: number;
    passed_checks: number;
    documents_with_errors: number;
  };
};

export default function MetricsPage() {
  const { data: metrics } = useQuery<MetricsResponse>({
    queryKey: ["metrics-tenant"],
    queryFn: () => api.get("/api/v1/metrics").then((r) => r.data),
  });

  // Latest documents fetch — used only for per-document averages
  const { data: recent } = useQuery<DocumentListResponse>({
    queryKey: ["metrics-recent"],
    queryFn: () =>
      api.get("/api/v1/documents", { params: { page_size: 100 } }).then((r) => r.data),
  });
  const docs: Document[] = recent?.items ?? [];

  const processedDocs = docs.filter(
    (d) =>
      (d.status === "approved" || d.status === "needs_review" || d.status === "rejected") &&
      d.doc_type !== "unknown"
  );
  const withConf = processedDocs.filter((d) => d.overall_confidence != null);
  const withGround = processedDocs.filter((d) => d.grounding_rate != null);
  const avgConf = withConf.length
    ? withConf.reduce((s, d) => s + (d.overall_confidence ?? 0), 0) / withConf.length
    : null;
  const avgGrounding = withGround.length
    ? withGround.reduce((s, d) => s + (d.grounding_rate ?? 0), 0) / withGround.length
    : null;
  const withCost = processedDocs.filter((d) => (d.total_cost_usd ?? 0) > 0);
  const avgCost = withCost.length
    ? withCost.reduce((s, d) => s + (d.total_cost_usd ?? 0), 0) / withCost.length
    : null;

  const total = metrics?.total_documents ?? 0;
  const byStatus = metrics?.by_status ?? {};
  const approved = byStatus["approved"] ?? 0;
  const needsReview = byStatus["needs_review"] ?? 0;
  const rejected = byStatus["rejected"] ?? 0;
  const failed = byStatus["failed"] ?? 0;
  const byType = metrics?.by_doc_type ?? {};
  const processedTotal = metrics?.processed_documents ?? Object.values(byType).reduce((a, b) => a + b, 0);

  return (
    <div className="p-8">
      <div className="max-w-4xl mx-auto">
        <div className="flex items-center gap-3 mb-6">
          <BarChart3 className="w-6 h-6 text-blue-600" />
          <h2 className="text-2xl font-bold text-gray-900">Metrics</h2>
        </div>

        <section className="mb-8">
          <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-4">
            Live — all documents
          </h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
            <StatCard
              label="Total documents"
              value={String(total)}
              icon={<FileText className="w-5 h-5 text-blue-600" />}
              color="bg-blue-50"
            />
            <StatCard
              label="Avg confidence"
              value={avgConf != null ? `${Math.round(avgConf * 100)}%` : "—"}
              icon={<TrendingUp className="w-5 h-5 text-green-600" />}
              color="bg-green-50"
            />
            <StatCard
              label="Avg grounding"
              value={avgGrounding != null ? `${Math.round(avgGrounding * 100)}%` : "—"}
              icon={<TrendingUp className="w-5 h-5 text-purple-600" />}
              color="bg-purple-50"
            />
            <StatCard
              label={withCost.length ? "Avg cost / paid doc" : "Cost / doc"}
              value={
                withCost.length
                  ? `$${avgCost!.toFixed(4)}`
                  : "local model · $0"
              }
              icon={<DollarSign className="w-5 h-5 text-yellow-600" />}
              color="bg-yellow-50"
            />
          </div>

          <div className="bg-white border border-gray-200 rounded-xl p-5">
            <p className="text-sm font-medium text-gray-700 mb-4">
              Status breakdown — all {total} documents
            </p>
            <div className="space-y-3">
              {[
                { label: "Approved", count: approved, color: "bg-green-500", emoji: "✅" },
                { label: "Needs review", count: needsReview, color: "bg-yellow-500", emoji: "⚠" },
                { label: "Rejected", count: rejected, color: "bg-red-500", emoji: "❌" },
                { label: "Failed", count: failed, color: "bg-gray-400", emoji: "💥" },
              ].map(({ label, count, color, emoji }) => {
                const pct = total ? Math.round((count / total) * 100) : 0;
                return (
                  <div key={label}>
                    <div className="flex justify-between text-sm mb-1">
                      <span className="text-gray-600">
                        {emoji} {label}
                      </span>
                      <span className="font-medium text-gray-900">{count}</span>
                    </div>
                    <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                      <div
                        className={`h-full ${color} rounded-full transition-all duration-500`}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        <section className="mb-8">
          <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-4">
            Documents by type — classified documents only
          </h3>
          <div className="bg-white border border-gray-200 rounded-xl p-5">
            <div className="space-y-3">
              {Object.entries(byType).map(([type, count]) => {
                const pct = processedTotal ? Math.round((count / processedTotal) * 100) : 0;
                return (
                  <div key={type}>
                    <div className="flex justify-between text-sm mb-1">
                      <span className="text-gray-600 capitalize">
                        {type.replace(/_/g, " ")}
                      </span>
                      <span className="font-medium text-gray-900">{count}</span>
                    </div>
                    <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-blue-400 rounded-full transition-all duration-500"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
              {Object.keys(byType).length === 0 && (
                <p className="text-sm text-gray-400 text-center py-4">
                  No classified documents yet.
                </p>
              )}
            </div>
          </div>
        </section>

        <section>
          <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-4">
            Validation & processing summary
          </h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <StatCard
              label="Classified documents"
              value={String(processedTotal)}
              icon={<FileText className="w-5 h-5 text-blue-600" />}
              color="bg-blue-50"
            />
            <StatCard
              label="Auto-approved"
              value={String(approved)}
              icon={<CheckCircle className="w-5 h-5 text-green-600" />}
              color="bg-green-50"
            />
            <StatCard
              label="Needed review"
              value={String(needsReview)}
              icon={<TrendingUp className="w-5 h-5 text-yellow-600" />}
              color="bg-yellow-50"
            />
            <StatCard
              label="Docs with failed checks"
              value={String(metrics?.validation?.documents_with_errors ?? 0)}
              icon={<CheckCircle className="w-5 h-5 text-red-600" />}
              color="bg-red-50"
            />
          </div>
          <p className="text-xs text-gray-400 mt-3">
            Confidence and grounding averages are computed over the latest
            {" "}{docs.length} uploaded documents; all counts are tenant-wide.
          </p>
        </section>
      </div>
    </div>
  );
}

function StatCard({
  label, value, icon, color,
}: {
  label: string; value: string; icon: React.ReactNode; color: string;
}) {
  return (
    <div className={`${color} rounded-xl p-4`}>
      <div className="flex items-center gap-2 mb-1">{icon}</div>
      <p className="text-2xl font-bold text-gray-900">{value}</p>
      <p className="text-xs text-gray-500 mt-0.5">{label}</p>
    </div>
  );
}

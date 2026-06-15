import { FileText, Calendar, Loader2, CheckCircle2 } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { DocumentStats } from "@/lib/api";

interface StatsCardsProps {
  stats: DocumentStats;
}

const statConfig = [
  {
    key: "total_documents" as const,
    label: "Total Documents",
    icon: FileText,
    color: "text-cyan-500",
    bg: "bg-cyan-500/10",
  },
  {
    key: "uploaded_today" as const,
    label: "Uploaded Today",
    icon: Calendar,
    color: "text-blue-500",
    bg: "bg-blue-500/10",
  },
  {
    key: "processing_count" as const,
    label: "Processing",
    icon: Loader2,
    color: "text-amber-500",
    bg: "bg-amber-500/10",
  },
  {
    key: "completed_count" as const,
    label: "Completed Reports",
    icon: CheckCircle2,
    color: "text-emerald-500",
    bg: "bg-emerald-500/10",
  },
];

export function StatsCards({ stats }: StatsCardsProps) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {statConfig.map(({ key, label, icon: Icon, color, bg }) => (
        <Card key={key} className="border-border/50">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              {label}
            </CardTitle>
            <div className={`rounded-lg p-2 ${bg}`}>
              <Icon className={`h-4 w-4 ${color}`} />
            </div>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold">{stats[key]}</div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}

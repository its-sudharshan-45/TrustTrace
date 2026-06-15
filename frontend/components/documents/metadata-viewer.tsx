"use client";

import { useCallback, useMemo, useState } from "react";
import { Check, ChevronDown, ChevronRight, Copy } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

interface MetadataViewerProps {
  data: Record<string, unknown>;
}

function JsonNode({
  label,
  value,
  depth,
  forceExpand,
}: {
  label: string;
  value: unknown;
  depth: number;
  forceExpand: boolean | null;
}) {
  const [localOpen, setLocalOpen] = useState(depth < 1);

  const isOpen = forceExpand === null ? localOpen : forceExpand;
  const isObject = value !== null && typeof value === "object";
  const isArray = Array.isArray(value);
  const isExpandable = isObject && (isArray ? value.length > 0 : Object.keys(value as object).length > 0);

  if (!isExpandable) {
    const display =
      value === null || value === undefined
        ? "—"
        : typeof value === "string"
          ? value
          : JSON.stringify(value);

    return (
      <div
        className="flex gap-2 py-0.5 text-sm"
        style={{ paddingLeft: depth * 16 }}
      >
        <span className="shrink-0 font-medium text-muted-foreground">
          {label}:
        </span>
        <span className="break-all">{display}</span>
      </div>
    );
  }

  const entries = isArray
    ? (value as unknown[]).map((v, i) => [String(i), v] as const)
    : Object.entries(value as Record<string, unknown>);

  return (
    <div style={{ paddingLeft: depth * 16 }}>
      <button
        type="button"
        className="flex items-center gap-1 py-0.5 text-sm font-medium hover:text-primary"
        onClick={() => setLocalOpen(!localOpen)}
      >
        {isOpen ? (
          <ChevronDown className="h-3.5 w-3.5" />
        ) : (
          <ChevronRight className="h-3.5 w-3.5" />
        )}
        {label}
        <span className="font-normal text-muted-foreground">
          {isArray ? `[${entries.length}]` : `{${entries.length}}`}
        </span>
      </button>
      {isOpen &&
        entries.map(([key, child]) => (
          <JsonNode
            key={`${label}-${key}`}
            label={key}
            value={child}
            depth={depth + 1}
            forceExpand={forceExpand}
          />
        ))}
    </div>
  );
}

export function MetadataViewer({ data }: MetadataViewerProps) {
  const [forceExpand, setForceExpand] = useState<boolean | null>(null);
  const [copied, setCopied] = useState(false);

  const jsonText = useMemo(() => JSON.stringify(data, null, 2), [data]);

  const handleCopy = useCallback(async () => {
    try {
      await navigator.clipboard.writeText(jsonText);
      setCopied(true);
      toast.success("Metadata copied to clipboard");
      setTimeout(() => setCopied(false), 2000);
    } catch {
      toast.error("Failed to copy metadata");
    }
  }, [jsonText]);

  const handleExpandAll = () => setForceExpand(true);
  const handleCollapseAll = () => setForceExpand(false);

  if (!data || Object.keys(data).length === 0) {
    return (
      <Card className="border-dashed border-border/50">
        <CardContent className="py-8 text-center text-muted-foreground">
          No metadata available.
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="border-border/50">
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2 space-y-0 pb-4">
        <CardTitle className="text-lg">Raw Metadata (JSON)</CardTitle>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" onClick={handleExpandAll}>
            Expand All
          </Button>
          <Button variant="outline" size="sm" onClick={handleCollapseAll}>
            Collapse All
          </Button>
          <Button variant="outline" size="sm" onClick={handleCopy}>
            {copied ? (
              <Check className="h-4 w-4 text-emerald-500" />
            ) : (
              <Copy className="h-4 w-4" />
            )}
            Copy Metadata
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        <div className="max-h-[480px] overflow-auto rounded-lg bg-muted/30 p-4 font-mono text-sm">
          {Object.entries(data).map(([key, value]) => (
            <JsonNode
              key={key}
              label={key}
              value={value}
              depth={0}
              forceExpand={forceExpand}
            />
          ))}
        </div>
      </CardContent>
    </Card>
  );
}

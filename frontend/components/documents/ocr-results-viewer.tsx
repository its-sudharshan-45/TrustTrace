"use client";

import { useState } from "react";
import { Check, ChevronDown, ChevronUp, Copy } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

interface OcrResultsViewerProps {
  text: string;
}

const COLLAPSE_THRESHOLD = 600;

export function OcrResultsViewer({ text }: OcrResultsViewerProps) {
  const [expanded, setExpanded] = useState(false);
  const [copied, setCopied] = useState(false);

  const isLong = text.length > COLLAPSE_THRESHOLD;
  const displayText =
    isLong && !expanded ? text.slice(0, COLLAPSE_THRESHOLD) + "…" : text;

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      toast.success("Text copied to clipboard");
      setTimeout(() => setCopied(false), 2000);
    } catch {
      toast.error("Failed to copy text");
    }
  };

  if (!text) {
    return (
      <Card className="border-dashed border-border/50">
        <CardContent className="py-8 text-center text-muted-foreground">
          No text was extracted from this document.
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="border-border/50">
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-4">
        <CardTitle className="text-lg">Extracted Text</CardTitle>
        <Button variant="outline" size="sm" onClick={handleCopy}>
          {copied ? (
            <Check className="h-4 w-4 text-emerald-500" />
          ) : (
            <Copy className="h-4 w-4" />
          )}
          Copy Text
        </Button>
      </CardHeader>
      <CardContent>
        <pre className="whitespace-pre-wrap rounded-lg bg-muted/30 p-4 text-sm leading-relaxed">
          {displayText}
        </pre>
        {isLong && (
          <Button
            variant="ghost"
            size="sm"
            className="mt-3"
            onClick={() => setExpanded(!expanded)}
          >
            {expanded ? (
              <>
                <ChevronUp className="h-4 w-4" />
                Show Less
              </>
            ) : (
              <>
                <ChevronDown className="h-4 w-4" />
                Show Full Text ({text.length.toLocaleString()} characters)
              </>
            )}
          </Button>
        )}
      </CardContent>
    </Card>
  );
}

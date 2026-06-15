"use client";

import { useState } from "react";
import { Download, ZoomIn, ZoomOut } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

interface ElaPreviewProps {
  imageUrl: string;
  pageNumber?: number;
}

export function ElaPreview({ imageUrl, pageNumber }: ElaPreviewProps) {
  const [zoom, setZoom] = useState(1);

  const handleZoomIn = () => setZoom((z) => Math.min(z + 0.25, 3));
  const handleZoomOut = () => setZoom((z) => Math.max(z - 0.25, 0.5));

  const handleDownload = async () => {
    try {
      const response = await fetch(imageUrl);
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `ela-preview${pageNumber ? `-page-${pageNumber}` : ""}.png`;
      link.click();
      URL.revokeObjectURL(url);
      toast.success("ELA image downloaded");
    } catch {
      toast.error("Failed to download ELA image");
    }
  };

  return (
    <Card className="border-border/50">
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2 space-y-0 pb-4">
        <CardTitle className="text-lg">
          ELA Preview
          {pageNumber ? ` (Page ${pageNumber})` : ""}
        </CardTitle>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" onClick={handleZoomOut}>
            <ZoomOut className="h-4 w-4" />
            Zoom Out
          </Button>
          <Button variant="outline" size="sm" onClick={handleZoomIn}>
            <ZoomIn className="h-4 w-4" />
            Zoom In
          </Button>
          <Button variant="outline" size="sm" onClick={handleDownload}>
            <Download className="h-4 w-4" />
            Download
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        <div className="overflow-auto rounded-lg border border-border/50 bg-muted/20 p-4">
          <img
            src={imageUrl}
            alt="Error Level Analysis preview"
            className="mx-auto transition-transform duration-200"
            style={{ transform: `scale(${zoom})`, transformOrigin: "top center" }}
          />
        </div>
        <p className="mt-2 text-xs text-muted-foreground">
          Brighter regions indicate higher compression-level differences between
          the original and recompressed image.
        </p>
      </CardContent>
    </Card>
  );
}

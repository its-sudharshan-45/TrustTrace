import { History } from "lucide-react";
import { Navbar } from "@/components/layout/navbar";
import { Card, CardContent } from "@/components/ui/card";

export default function HistoryPage() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar showNav />
      <main className="container mx-auto flex-1 px-4 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold tracking-tight">User History</h1>
          <p className="text-muted-foreground">
            Your document activity history will be tracked here.
          </p>
        </div>
        <Card className="border-dashed border-border/50">
          <CardContent className="flex flex-col items-center justify-center py-16 text-center">
            <History className="mb-4 h-12 w-12 text-muted-foreground" />
            <p className="text-lg font-medium">No history available</p>
            <p className="mt-1 text-sm text-muted-foreground">
              Activity from uploads and verifications will show up here.
            </p>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}

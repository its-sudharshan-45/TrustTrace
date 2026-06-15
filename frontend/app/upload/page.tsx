"use client";

import { Navbar } from "@/components/layout/navbar";
import { FileUploader } from "@/components/upload/file-uploader";

export default function UploadPage() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar showNav />

      <main className="container mx-auto flex-1 px-4 py-8">
        <div className="mx-auto max-w-2xl">
          <div className="mb-8 text-center">
            <h1 className="text-3xl font-bold tracking-tight">Upload Document</h1>
            <p className="mt-2 text-muted-foreground">
              Upload PDF or image files for secure storage and future analysis
            </p>
          </div>
          <FileUploader />
        </div>
      </main>
    </div>
  );
}

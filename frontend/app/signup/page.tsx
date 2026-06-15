import { Suspense } from "react";
import { SignupForm } from "@/components/auth/signup-form";
import { OAuthErrorHandler } from "@/components/auth/oauth-error-handler";
import { Navbar } from "@/components/layout/navbar";

export default function SignupPage() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main className="flex flex-1 items-center justify-center px-4 py-12">
        <div className="absolute inset-0 grid-bg opacity-30" />
        <div className="relative w-full max-w-md">
          <Suspense fallback={null}>
            <OAuthErrorHandler />
          </Suspense>
          <SignupForm />
        </div>
      </main>
    </div>
  );
}

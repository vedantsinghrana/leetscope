"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { clearStoredUserId } from "@/lib/session";

export default function Navbar() {
  const router = useRouter();

  return (
    <nav className="flex items-center justify-between border-b border-slate-200 bg-white px-6 py-4">
      <Link href="/dashboard" className="text-lg font-bold text-slate-900">
        LeetScope
      </Link>
      <div className="flex items-center gap-4 text-sm">
        <Link href="/dashboard" className="text-slate-600 hover:text-slate-900">
          Dashboard
        </Link>
        <Link href="/test" className="text-slate-600 hover:text-slate-900">
          Mock Test
        </Link>
        <Link href="/review" className="text-slate-600 hover:text-slate-900">
          Review Queue
        </Link>
        <button
          onClick={() => {
            clearStoredUserId();
            router.push("/");
          }}
          className="text-slate-400 hover:text-slate-700"
        >
          Sign out
        </button>
      </div>
    </nav>
  );
}

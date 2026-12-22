"use client";

import Link from "next/link";

import { useSession } from "@/components/account/session";
import { buttonVariants } from "@/components/ui/button";

export function StartLink() {
  const { token } = useSession();
  return (
    <Link href={token ? "/genie" : "/signup"} className={buttonVariants({ size: "lg" })}>
      Start ordering
    </Link>
  );
}

export function AccountLink() {
  const { token } = useSession();
  return (
    <Link href={token ? "/genie" : "/login"} className={buttonVariants({ variant: "ghost" })}>
      {token ? "Open Genie" : "Log in"}
    </Link>
  );
}

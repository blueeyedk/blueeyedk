import Link from "next/link";
import { Code2 } from "lucide-react";

import { Button } from "@/components/ui/button";

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-50 border-b border-border/60 bg-background/80 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-5xl items-center justify-between px-6">
        <Link
          href="/"
          className="font-mono text-sm font-semibold tracking-tight text-foreground transition-colors hover:text-primary"
        >
          blueeyedk
        </Link>
        <Button variant="ghost" size="sm" asChild>
          <a
            href="https://github.com/blueeyedk"
            target="_blank"
            rel="noopener noreferrer"
          >
            <Code2 data-icon="inline-start" />
            GitHub
          </a>
        </Button>
      </div>
    </header>
  );
}

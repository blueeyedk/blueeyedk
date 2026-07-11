"use client";

import { Button } from "@/components/ui/button";
import type { ProjectCategory } from "@/lib/types";
import { PROJECT_CATEGORIES } from "@/lib/types";
import { cn } from "@/lib/utils";

interface CategoryFilterProps {
  selected: ProjectCategory | "all";
  onChange: (category: ProjectCategory | "all") => void;
}

export function CategoryFilter({ selected, onChange }: CategoryFilterProps) {
  return (
    <div className="flex flex-wrap gap-2">
      {PROJECT_CATEGORIES.map((category) => (
        <Button
          key={category.value}
          variant={selected === category.value ? "default" : "outline"}
          size="sm"
          onClick={() => onChange(category.value)}
          className={cn(
            selected === category.value &&
              "bg-primary text-primary-foreground hover:bg-primary/90",
          )}
        >
          {category.label}
        </Button>
      ))}
    </div>
  );
}

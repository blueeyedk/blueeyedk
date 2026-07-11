"use client";

import { useMemo, useState } from "react";

import { CategoryFilter } from "@/components/category-filter";
import { ProjectGrid } from "@/components/project-grid";
import { Separator } from "@/components/ui/separator";
import { filterProjectsByCategory } from "@/lib/projects";
import type { Project, ProjectCategory } from "@/lib/types";

interface ProjectPortfolioProps {
  projects: Project[];
}

export function ProjectPortfolio({ projects }: ProjectPortfolioProps) {
  const [category, setCategory] = useState<ProjectCategory | "all">("all");

  const filteredProjects = useMemo(
    () => filterProjectsByCategory(projects, category),
    [projects, category],
  );

  const featuredProjects = useMemo(
    () => filteredProjects.filter((project) => project.featured),
    [filteredProjects],
  );

  const remainingProjects = useMemo(() => {
    if (category !== "all") {
      return filteredProjects;
    }

    return filteredProjects.filter((project) => !project.featured);
  }, [category, filteredProjects]);

  const showFeatured = category === "all" && featuredProjects.length > 0;
  const showRemaining = category !== "all" || remainingProjects.length > 0;

  return (
    <section className="mx-auto max-w-5xl space-y-10 px-6 pb-20">
      <CategoryFilter selected={category} onChange={setCategory} />

      {showFeatured && (
        <div className="space-y-4">
          <h2 className="text-sm font-medium uppercase tracking-wider text-muted-foreground">
            Featured
          </h2>
          <ProjectGrid projects={featuredProjects} featured />
        </div>
      )}

      {showFeatured && showRemaining && <Separator />}

      {showRemaining && (
        <div className="space-y-4">
          {category === "all" && (
            <h2 className="text-sm font-medium uppercase tracking-wider text-muted-foreground">
              All projects
            </h2>
          )}
          {category !== "all" && (
            <h2 className="text-sm font-medium uppercase tracking-wider text-muted-foreground">
              {category.toUpperCase()} projects
            </h2>
          )}
          <ProjectGrid projects={remainingProjects} />
        </div>
      )}

      {!showFeatured && !showRemaining && (
        <ProjectGrid projects={[]} />
      )}
    </section>
  );
}

import { ProjectCard } from "@/components/project-card";
import type { Project } from "@/lib/types";

interface ProjectGridProps {
  projects: Project[];
  featured?: boolean;
  emptyMessage?: string;
}

export function ProjectGrid({
  projects,
  featured = false,
  emptyMessage = "No projects in this category yet.",
}: ProjectGridProps) {
  if (projects.length === 0) {
    return (
      <p className="rounded-xl border border-dashed border-border px-6 py-12 text-center text-sm text-muted-foreground">
        {emptyMessage}
      </p>
    );
  }

  return (
    <div className="grid gap-6 md:grid-cols-2">
      {projects.map((project) => (
        <ProjectCard
          key={project.slug}
          project={project}
          featured={featured || project.featured}
        />
      ))}
    </div>
  );
}

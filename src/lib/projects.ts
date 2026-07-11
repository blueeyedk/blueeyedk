import { projects } from "@/data/projects";
import type { Project, ProjectCategory } from "@/lib/types";
import { PROJECT_CATEGORIES } from "@/lib/types";

export function getProjects(): Project[] {
  return projects;
}

export function getProjectBySlug(slug: string): Project | undefined {
  return projects.find((project) => project.slug === slug);
}

export function getFeaturedProjects(): Project[] {
  return projects.filter((project) => project.featured);
}

export function getCategories() {
  return PROJECT_CATEGORIES;
}

export function filterProjectsByCategory(
  projectList: Project[],
  category: ProjectCategory | "all",
): Project[] {
  if (category === "all") {
    return projectList;
  }

  return projectList.filter((project) => project.category === category);
}

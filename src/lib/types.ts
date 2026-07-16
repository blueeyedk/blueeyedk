export type ProjectCategory = "rag" | "ai" | "web" | "other";
export type ProjectStatus = "active" | "in-progress" | "complete";

export interface Project {
  slug: string;
  name: string;
  tagline: string;
  description: string;
  longDescription?: string;
  highlights?: string[];
  image?: string;
  imageAlt?: string;
  githubUrl: string;
  demoUrl?: string;
  tags: string[];
  category: ProjectCategory;
  techStack: string[];
  status: ProjectStatus;
  featured?: boolean;
}

export const PROJECT_CATEGORIES: {
  value: ProjectCategory | "all";
  label: string;
}[] = [
  { value: "all", label: "All" },
  { value: "rag", label: "RAG" },
  { value: "ai", label: "AI" },
  { value: "web", label: "Web" },
  { value: "other", label: "Other" },
];

export const CATEGORY_LABELS: Record<ProjectCategory, string> = {
  rag: "RAG",
  ai: "AI",
  web: "Web",
  other: "Other",
};

export const STATUS_LABELS: Record<ProjectStatus, string> = {
  active: "Active",
  "in-progress": "In Progress",
  complete: "Complete",
};

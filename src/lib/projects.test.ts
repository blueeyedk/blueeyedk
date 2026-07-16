import { describe, expect, it } from "vitest";

import {
  filterProjectsByCategory,
  getCategories,
  getFeaturedProjects,
  getProjectBySlug,
  getProjects,
} from "@/lib/projects";

describe("projects helpers", () => {
  it("returns the RAG project by slug", () => {
    const project = getProjectBySlug("rag");

    expect(project).toBeDefined();
    expect(project?.name).toBe("RAG");
    expect(project?.githubUrl).toBe("https://github.com/blueeyedk/RAG");
    expect(project?.image).toBe("/projects/rag.png");
    expect(project?.imageAlt).toContain("RAG Knowledge Assistant");
  });

  it("returns the JobTracker project by slug", () => {
    const project = getProjectBySlug("jobtracker");

    expect(project).toBeDefined();
    expect(project?.name).toBe("JobTracker");
    expect(project?.githubUrl).toBe("https://github.com/blueeyedk/JobTracker");
    expect(project?.demoUrl).toBe("https://job-tracker-kappa-ruby.vercel.app");
  });

  it("returns undefined for an unknown slug", () => {
    expect(getProjectBySlug("does-not-exist")).toBeUndefined();
  });

  it("includes featured projects in getProjects", () => {
    const allProjects = getProjects();
    const featured = getFeaturedProjects();

    expect(allProjects.length).toBeGreaterThan(0);
    expect(featured.some((project) => project.slug === "rag")).toBe(true);
  });

  it("filters projects by category", () => {
    const ragProjects = filterProjectsByCategory(getProjects(), "rag");
    const webProjects = filterProjectsByCategory(getProjects(), "web");
    const aiProjects = filterProjectsByCategory(getProjects(), "ai");
    const allProjects = filterProjectsByCategory(getProjects(), "all");

    expect(ragProjects.every((project) => project.category === "rag")).toBe(
      true,
    );
    expect(webProjects.some((project) => project.slug === "jobtracker")).toBe(
      true,
    );
    expect(aiProjects).toHaveLength(0);
    expect(allProjects).toHaveLength(getProjects().length);
  });

  it("exposes category options", () => {
    const categories = getCategories();

    expect(categories.map((category) => category.value)).toContain("rag");
    expect(categories.map((category) => category.value)).toContain("all");
  });
});

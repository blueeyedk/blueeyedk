import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, ExternalLink } from "lucide-react";

import { SiteHeader } from "@/components/site-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { getProjectBySlug, getProjects } from "@/lib/projects";
import { CATEGORY_LABELS, STATUS_LABELS } from "@/lib/types";

interface ProjectPageProps {
  params: Promise<{ slug: string }>;
}

export async function generateStaticParams() {
  return getProjects().map((project) => ({ slug: project.slug }));
}

export async function generateMetadata({
  params,
}: ProjectPageProps): Promise<Metadata> {
  const { slug } = await params;
  const project = getProjectBySlug(slug);

  if (!project) {
    return { title: "Project not found" };
  }

  return {
    title: `${project.name} — blueeyedk`,
    description: project.description,
  };
}

export default async function ProjectPage({ params }: ProjectPageProps) {
  const { slug } = await params;
  const project = getProjectBySlug(slug);

  if (!project) {
    notFound();
  }

  const bodyText = project.longDescription ?? project.description;

  return (
    <>
      <SiteHeader />
      <main className="mx-auto max-w-3xl px-6 pb-20 pt-10">
        <Button variant="ghost" size="sm" asChild className="mb-8 -ml-2">
          <Link href="/">
            <ArrowLeft data-icon="inline-start" />
            Back to portfolio
          </Link>
        </Button>

        <div className="space-y-4">
          <p className="font-mono text-xs uppercase tracking-widest text-primary">
            {CATEGORY_LABELS[project.category]}
          </p>
          <h1 className="text-3xl font-semibold tracking-tight md:text-4xl">
            {project.name}
          </h1>
          <p className="text-lg text-muted-foreground">{project.tagline}</p>
        </div>

        <div className="mt-6 flex flex-wrap gap-2">
          <Badge variant="outline">{STATUS_LABELS[project.status]}</Badge>
          {project.tags.map((tag) => (
            <Badge key={tag} variant="secondary">
              {tag}
            </Badge>
          ))}
        </div>

        <Separator className="my-8" />

        <div className="space-y-6">
          <p className="text-base leading-relaxed text-muted-foreground">
            {bodyText}
          </p>

          {project.highlights && project.highlights.length > 0 && (
            <div className="space-y-3">
              <h2 className="text-sm font-medium uppercase tracking-wider text-foreground">
                Highlights
              </h2>
              <ul className="space-y-2">
                {project.highlights.map((highlight) => (
                  <li
                    key={highlight}
                    className="flex items-start gap-2 text-sm text-muted-foreground"
                  >
                    <span className="mt-1.5 size-1.5 shrink-0 rounded-full bg-primary" />
                    {highlight}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="space-y-3">
            <h2 className="text-sm font-medium uppercase tracking-wider text-foreground">
              Tech stack
            </h2>
            <div className="flex flex-wrap gap-2">
              {project.techStack.map((tech) => (
                <span
                  key={tech}
                  className="rounded-md bg-muted px-3 py-1 font-mono text-sm text-muted-foreground"
                >
                  {tech}
                </span>
              ))}
            </div>
          </div>
        </div>

        <div className="mt-10 flex flex-wrap gap-3">
          <Button asChild>
            <a
              href={project.githubUrl}
              target="_blank"
              rel="noopener noreferrer"
            >
              <ExternalLink data-icon="inline-start" />
              View on GitHub
            </a>
          </Button>
          {project.demoUrl && (
            <Button variant="outline" asChild>
              <a href={project.demoUrl} target="_blank" rel="noopener noreferrer">
                Live demo
              </a>
            </Button>
          )}
        </div>
      </main>
    </>
  );
}

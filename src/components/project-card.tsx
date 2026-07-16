import Image from "next/image";
import Link from "next/link";
import { ArrowUpRight, ExternalLink } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { CATEGORY_LABELS, STATUS_LABELS, type Project } from "@/lib/types";
import { cn } from "@/lib/utils";

interface ProjectCardProps {
  project: Project;
  featured?: boolean;
}

export function ProjectCard({ project, featured = false }: ProjectCardProps) {
  return (
    <Card
      className={cn(
        "transition-colors hover:border-primary/30 hover:ring-primary/20",
        featured && "border-primary/20 ring-primary/10",
        project.image && "pt-0",
      )}
    >
      {project.image && (
        <div className="relative aspect-[16/10] w-full overflow-hidden bg-muted">
          <Image
            src={project.image}
            alt={project.imageAlt ?? `${project.name} screenshot`}
            fill
            className="object-cover object-top transition-transform duration-300 group-hover/card:scale-[1.02]"
            sizes="(max-width: 768px) 100vw, (max-width: 1200px) 50vw, 33vw"
            priority={featured}
          />
        </div>
      )}
      <CardHeader>
        <div className="flex items-start justify-between gap-3">
          <div className="space-y-1">
            <CardTitle className="text-lg">{project.name}</CardTitle>
            <CardDescription>{project.tagline}</CardDescription>
          </div>
          {featured && (
            <Badge variant="secondary" className="shrink-0">
              Featured
            </Badge>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <p className="text-sm leading-relaxed text-muted-foreground">
          {project.description}
        </p>
        <div className="flex flex-wrap gap-2">
          <Badge variant="outline">{CATEGORY_LABELS[project.category]}</Badge>
          <Badge variant="outline">{STATUS_LABELS[project.status]}</Badge>
          {project.tags.map((tag) => (
            <Badge key={tag} variant="secondary">
              {tag}
            </Badge>
          ))}
        </div>
        <div className="flex flex-wrap gap-1.5">
          {project.techStack.map((tech) => (
            <span
              key={tech}
              className="rounded-md bg-muted px-2 py-0.5 font-mono text-xs text-muted-foreground"
            >
              {tech}
            </span>
          ))}
        </div>
      </CardContent>
      <CardFooter className="gap-2 border-t-0 bg-transparent pt-0">
        <Button variant="outline" size="sm" asChild>
          <a
            href={project.githubUrl}
            target="_blank"
            rel="noopener noreferrer"
          >
            <ExternalLink data-icon="inline-start" />
            GitHub
          </a>
        </Button>
        {project.demoUrl && (
          <Button variant="outline" size="sm" asChild>
            <a href={project.demoUrl} target="_blank" rel="noopener noreferrer">
              <ArrowUpRight data-icon="inline-start" />
              Demo
            </a>
          </Button>
        )}
        <Button variant="ghost" size="sm" asChild className="ml-auto">
          <Link href={`/projects/${project.slug}`}>
            Read more
            <ArrowUpRight data-icon="inline-end" />
          </Link>
        </Button>
      </CardFooter>
    </Card>
  );
}

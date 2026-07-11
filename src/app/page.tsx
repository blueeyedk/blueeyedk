import { SiteHeader } from "@/components/site-header";
import { Hero } from "@/components/hero";
import { ProjectPortfolio } from "@/components/project-portfolio";
import { getProjects } from "@/lib/projects";

export default function Home() {
  const projects = getProjects();

  return (
    <>
      <SiteHeader />
      <main>
        <Hero />
        <ProjectPortfolio projects={projects} />
      </main>
    </>
  );
}

import type { Project } from "@/lib/types";

export const projects: Project[] = [
  {
    slug: "rag",
    name: "RAG",
    tagline: "Retrieval-augmented generation pipeline",
    description:
      "End-to-end RAG implementation — ingestion, embedding, retrieval, and generation.",
    longDescription:
      "A full retrieval-augmented generation stack built to demonstrate practical AI engineering: from document ingestion and chunking through embedding, vector search, and LLM-grounded response generation.",
    highlights: [
      "Document ingestion and chunking",
      "Vector search and retrieval",
      "LLM-grounded responses",
    ],
    image: "/projects/rag.png",
    imageAlt:
      "RAG Knowledge Assistant chat UI with source citations and retrieval status",
    githubUrl: "https://github.com/blueeyedk/RAG",
    tags: ["RAG", "AI", "Python"],
    category: "rag",
    techStack: ["Python"],
    status: "active",
    featured: true,
  },
  {
    slug: "jobtracker",
    name: "JobTracker",
    tagline: "Personal job application tracker for developer roles",
    description:
      "Track recruiter emails and calls, manage application status, and keep company details in one place.",
    longDescription:
      "A full-stack job tracking app for software developer roles. Log recruiter outreach, update pipeline status, search and filter opportunities, and persist everything in PostgreSQL — deployed on Vercel with a responsive table and card layout.",
    highlights: [
      "Unified list of recruiter emails and calls",
      "Status pipeline from New through Offer or Rejected",
      "Search, filter, and sort across company, role, and recruiter",
      "Full CRUD API with Prisma and PostgreSQL",
    ],
    githubUrl: "https://github.com/blueeyedk/JobTracker",
    demoUrl: "https://job-tracker-kappa-ruby.vercel.app",
    tags: ["Web", "Full Stack", "CRUD"],
    category: "web",
    techStack: ["Next.js", "TypeScript", "Prisma", "PostgreSQL", "Tailwind CSS"],
    status: "active",
  },
];

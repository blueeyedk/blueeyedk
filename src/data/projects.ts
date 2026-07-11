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
    githubUrl: "https://github.com/blueeyedk/RAG",
    tags: ["RAG", "AI", "Python"],
    category: "rag",
    techStack: ["Python"],
    status: "active",
    featured: true,
  },
];

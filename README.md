# blueeyedk

A portfolio site for codebases built by [blueeyedk](https://github.com/blueeyedk) — RAG pipelines, AI implementations, and other software projects.

## Getting started

```bash
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) to view the site.

## Adding a project

Projects are defined in [`src/data/projects.ts`](src/data/projects.ts). Add a new entry to the `projects` array:

```typescript
{
  slug: "my-project",
  name: "My Project",
  tagline: "Short one-liner",
  description: "Card description shown on the homepage.",
  longDescription: "Optional longer write-up for the detail page.",
  highlights: ["Key implementation detail 1", "Key implementation detail 2"],
  image: "/projects/my-project.png", // optional screenshot in public/
  imageAlt: "Optional alt text for the screenshot",
  githubUrl: "https://github.com/blueeyedk/my-project",
  demoUrl: "https://optional-demo.example.com",
  tags: ["AI", "TypeScript"],
  category: "ai", // "rag" | "ai" | "web" | "other"
  techStack: ["TypeScript", "Next.js"],
  status: "active", // "active" | "in-progress" | "complete"
  featured: false,
}
```

Put screenshots in `public/projects/` and reference them with a path starting with `/projects/`.

No environment variables or API keys are required — the site reads from this static config.

## Scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | Start the development server |
| `npm run build` | Create a production build |
| `npm run start` | Serve the production build |
| `npm run lint` | Run ESLint |
| `npm run test` | Run unit tests |

## Deploy to Vercel

1. Push this repo to GitHub.
2. Import the project in the [Vercel dashboard](https://vercel.com/new), or run:

```bash
npx vercel --prod
```

No extra configuration is needed for a standard Next.js deployment.

## Stack

- [Next.js](https://nextjs.org/) (App Router)
- [TypeScript](https://www.typescriptlang.org/)
- [Tailwind CSS](https://tailwindcss.com/)
- [shadcn/ui](https://ui.shadcn.com/)

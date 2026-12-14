// Local services for ai-ticker. Ports are registered in ~/auto_agents/PORTS.md.
module.exports = {
  apps: [
    {
      name: "ai-ticker-api",
      cwd: __dirname + "/backend",
      script: ".venv/bin/uvicorn",
      args: "app.main:app --host 127.0.0.1 --port 7110",
      interpreter: "none",
      // Local dev reads the dev database; production reads Neon (DATABASE_URL in .env / Vercel).
      env: { DATABASE_URL: process.env.DATABASE_URL || "postgresql://ticker:ticker@127.0.0.1:5450/ticker_dev" },
      autorestart: true, max_restarts: 10, restart_delay: 3000, time: true,
    },
    {
      name: "ai-ticker-web",
      cwd: __dirname + "/web",
      script: "npm",
      args: "run start",
      interpreter: "none",
      env: { NODE_ENV: "production", NEXT_PUBLIC_API_URL: "http://127.0.0.1:7110" },
      autorestart: true, max_restarts: 10, restart_delay: 3000, time: true,
    },
  ],
};

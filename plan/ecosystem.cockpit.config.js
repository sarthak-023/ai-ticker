// Phasedoc cockpit for the ai-ticker arc: the shared cockpit, parameterized by env (never forked).
const P = "/home/sarthak/ai-ticker/plan";
module.exports = {
  apps: [{
    name: "phasedoc-ai-ticker",
    script: "/home/sarthak/auto_agents/cockpit/cockpit.py",
    interpreter: "/usr/bin/python3",
    env: {
      PHASEDOC_DB: `${P}/tasks.db`, PHASEDOC_PLAN: `${P}/PLAN.md`, PHASEDOC_ARCH: `${P}/ARCHITECTURE.md`,
      PHASEDOC_EXPLAINERS: `${P}/explainers.json`, PHASEDOC_RESOURCES: `${P}/resources.json`,
      PHASEDOC_PROGRESS: `${P}/PROGRESS.md`, PHASEDOC_TITLE: "ai-ticker",
      PHASEDOC_SUBTITLE: "Live AI market terminal · Phasedoc cockpit · builders only",
      PHASEDOC_HOST: "127.0.0.1", PHASEDOC_PORT: "7108",
    },
    autorestart: true, max_restarts: 10, restart_delay: 3000,
  }],
};

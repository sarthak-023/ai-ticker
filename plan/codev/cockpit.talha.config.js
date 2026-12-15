// Talha's cockpit for the co-development arc: the shared phasedoc cockpit (never forked), personal PM2,
// port 7331 from ~/Talha_Khan/PORTS.md. Sarthak runs his own cockpit with his own config.
const D = __dirname;
module.exports = {
  apps: [{
    name: "phasedoc-ai-ticker-codev",
    script: "/usr/bin/python3",
    interpreter: "none",
    args: ["-I", "/home/talha-khan/Talha_Khan/Code/phasedoc-cockpit/cockpit.py"],
    env: {
      PD_PORT: "7331", PD_HOST: "127.0.0.1", PD_DB: `${D}/tasks.db`, PD_THEME: "v2",
      PD_TITLE: "ai-ticker co-development",
      PD_SUBTITLE: "Talha and Sarthak · explorative, additive arc · builders only",
      PD_PLAN: `${D}/PLAN.md`, PD_ARCH: `${D}/ARCHITECTURE.md`, PD_EXPLAINERS: `${D}/explainers.json`,
      PD_RESOURCES: `${D}/resources.json`, PD_LOG: `${D}/PROGRESS.md`,
    },
    autorestart: true, max_restarts: 10, restart_delay: 3000,
    out_file: `${D}/logs/cockpit.out.log`, error_file: `${D}/logs/cockpit.err.log`,
  }],
};

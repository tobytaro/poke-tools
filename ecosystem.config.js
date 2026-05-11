module.exports = {
  apps: [{
    name: 'poke-tools',
    script: '/opt/homebrew/opt/python@3.14/bin/python3',
    args: 'server.py 8081',
    cwd: '/Users/openclaw/projects/poke-tools',
    interpreter: 'none',
    max_memory_restart: '500M',
    error_file: '/Users/openclaw/projects/poke-tools/logs/error.log',
    out_file: '/Users/openclaw/projects/poke-tools/logs/out.log',
    merge_logs: true,
    env: {
      PYTHONUNBUFFERED: '1'
    }
  }]
};

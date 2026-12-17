# Bash Aliases & Functions
# =========================================================================

# =========================================================================
# Startup
# =========================================================================
fastfetch

# =========================================================================
# Medical & Health Workflow
# =========================================================================
# Instantly opens your Type 2 Diabetes Remission Plan inside Neovim
# Diabetes log backup — paste into ~/.bash_aliases (where mealplan() lives),
# then reload with: source ~/.bash_aliases
# This does NOT define bkp — your own bkp program is left alone.
# It uses a separate diabetes-only helper, mealplan_bkp().

# mealplan_bkp <file> — copy <file> beside itself with a dated name.
# Example: diabetes_log_2026-11-29.md -> diabetes_log_2026-11-29.md.bak-20261129-213000
# The .bak-... suffix means the monthly summary script (which reads
# diabetes_log_*.md) never counts a backup as another day's log.
mealplan_bkp() {
  local file="$1"
  local stamp backup
  if [[ -z "$file" ]]; then
    printf 'mealplan_bkp: give me a file, e.g. mealplan_bkp ~/Documents/log/glusecose/diabetes_log_2026-11-29.md\n' >&2
    return 1
  fi
  if [[ ! -f "$file" ]]; then
    printf 'mealplan_bkp: no such file: %s\n' "$file" >&2
    return 1
  fi
  stamp=$(date +%Y%m%d-%H%M%S)
  backup="$file.bak-$stamp"
  # Never overwrite an older backup made in the same second.
  if [[ -e "$backup" ]]; then
    backup="$file.bak-$stamp-2"
  fi
  cp "$file" "$backup" || return 1
  printf 'Backed up to: %s\n' "$backup"
}

mealplan() {
  local template="$HOME/.local/share/mealplan/diabetes_meal_plan_template.md"
  local today file log_dir

  today=$(date +%F)
  # Recommended: change 'glusecose' to 'glucose' if desired, but kept as is for compatibility
  log_dir="$HOME/Documents/log/glusecose"
  file="$log_dir/diabetes_log_$today.md"

  if [[ ! -f "$template" ]]; then
    printf 'Template not found: %s\n' "$template" >&2
    return 1
  fi

  # Copy the clean template only when today's log doesn't exist yet.
  if [[ ! -f "$file" ]]; then
    # Ensure the parent directory tree exists before copying
    mkdir -p "$log_dir"
    cp "$template" "$file" || return 1
  fi

  # Back up today's log before the fill-in script saves over it in place.
  # Uses the diabetes-only helper above, NOT your general bkp program.
  mealplan_bkp "$file" || return 1

  # Call the isolated external utility script safely away from blesh
  python3 "$HOME/.local/bin/update_mealplan.py" "$file" "$today"

  nvim "$file"
}

alias h1cm='python3 ~/diabetes-log-summary.py --month $(date +%Y-%m)'
alias docreport='python3 ~/diabetes-log-summary.py --month $(date +%Y-%m)'
# =========================================================================
# System Navigation
# =========================================================================
alias ..="cd .."
alias ...="cd ../.."
alias ....="cd ../../.."
alias home="cd ~"

# =========================================================================
# Better Default Commands
# =========================================================================
# Force color, human-readable file sizes, and show hidden files
alias ls="ls --color=auto"
alias l="ls -CF"
alias ll="ls -lahF"
alias la="ls -A"
alias ld="ls -a --color=auto"
alias ff="fastfetch"

# =========================================================================
# Pattern Searching
# =========================================================================
alias grep="grep --color=auto"

# =========================================================================
# Environment Safety Nets (Confirm Changes)
# =========================================================================
alias rmi="rm -i"
alias cp="cp -i"
alias mv="mv -i"

# =========================================================================
# System Performance & Lifecycle Management
# =========================================================================
# Quick reload of the shell environment variables and rules
alias reload="clear && source ~/.bashrc && echo '🔄 Bash configuration successfully reloaded!'"
alias cls="clear"
alias task="journalctl --user -b | grep -i plasmashell | tail -50"

# =========================================================================
# Dotfiles & GNU Stow
# =========================================================================
# Jump instantly to your central dotfiles versioning repository
alias dot='cd ~/.dotfiles'

# Force a clean Stow refresh on your Neovim configurations recursively
alias dot-sync='cd ~/.dotfiles && stow -R nvim && echo "🔄 Stow symlinks refreshed!"'

# One-click backup sequence: Stows, adds, commits, and pushes your layout to GitHub
# Note: Uses pushd/popd to snapshot and return you to your starting working folder context.
dot-push() {
  pushd ~/.dotfiles >/dev/null || return 1
  stow -R nvim
  git add .
  git commit -m "${1:-'chore: automate dotfiles configuration synchronization update'}"
  git push origin main
  popd >/dev/null
}

# =========================================================================
# Git Workflow
# =========================================================================
# NOTE: gs/gss, ga/gaa and la/ld above are intentional variants, not
# duplicates — gs is the short status, gss the full status; ga stages
# everything, gaa stages named files; la hides . and .., ld shows them.
alias gs='git status -sb'          # Short, high-visibility branch summary status
alias gss='git status'             # Full raw repository status
alias gaa='git add'                # Stage specific targeted asset paths
alias ga='git add .'               # Stage every single modification locally
alias gc='git commit -m'           # Commit quickly with an inline message string
alias gp='git push -u origin main' # Stream local commits upstream to main branch
alias gl='git pull'                # Fetch and merge remote modifications cleanly
alias gd='git --no-pager diff'     # View localized uncommitted syntax delta differences without the pager
alias gdp='git diff'               # View localized uncommitted syntax delta differences with the pager
alias gll="git log --oneline --graph --decorate"

# Advanced tree graph log layout (Perfect for monitoring complex cross-machine merges)
alias glog="git log --graph --pretty=format:'%Cred%h%Creset -%C(yellow)%d%Creset %s %Cgreen(%cr) %C(bold blue)<%an>%Creset' --abbrev-commit"

# =========================================================================
# WordPress & Podman Container Workflows
# =========================================================================
alias wordpress='cd ~/projects/my-wordpress-site/'
# 1. Start your development environment and instantly repair volume locks
wp-start() {
  echo "🚀 Waking up your Podman WordPress infrastructure stack..."
  cd ~/projects/my-wordpress-site || return 1
  podman-compose up -d

  echo "🔒 Overriding container filesystem security masks..."
  podman unshare chown -R 0:33 wp-content
  podman unshare chmod -R 775 wp-content

  echo "✨ Development workspace is fully live at http://localhost:8080"
  echo "🛠️  Neovim permissions successfully unlocked!"
}

# 2. Stop your environment safely to save system resources
wp-stop() {
  echo "🛑 Shutting down container operations gracefully..."
  cd ~/projects/my-wordpress-site || return 1
  podman-compose down
  echo "🔌 Environment suspended."
}

# 3. Snapshot your code adjustments and push them upstream to GitHub
wp-push() {
  pushd ~/projects/my-wordpress-site >/dev/null || return 1
  echo "📦 Running Git workspace track check..."
  git status -sb

  git add .
  git commit -m "${1:-'feat: adjust custom layout architecture properties'}"
  git push origin main

  echo "🚀 Source code successfully secured on GitHub!"
  popd >/dev/null

}

fix-taskbar() {
  kquitapp6 plasmashell
  rm -rf ~/.cache/plasmashell
  kstart plasmashell
}

fixbar() {
  fix-taskbar
}

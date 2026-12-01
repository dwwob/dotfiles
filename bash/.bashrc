# ~/.dotfiles/bash/.bashrc

# Sample .bashrc for SUSE Linux
# Copyright (c) SUSE Software Solutions Germany GmbH
#
# There are 3 different types of shells in bash: the login shell, normal shell
# and interactive shell. Login shells read ~/.profile and interactive shells
# read ~/.bashrc; in our setup, /etc/profile sources ~/.bashrc - thus all
# settings made here will also take effect in a login shell.
#
# NOTE: It is recommended to make language settings in ~/.profile rather than
# here, since multilingual X sessions would not work properly if LANG is over-
# ridden in every subshell.

# =========================================================================
# TERMINAL FIXES
# =========================================================================

# Silence the standalone system tty tool reporting errors during Yakuake tab mapping
if [[ "$TERM" == "xterm-256color" || "$yakuake" || "$KONSOLE_VERSION" ]]; then
  function tty() {
    command tty "$@" 2>/dev/null
  }
fi

# =========================================================================
# DECORATIONS & PROMPT SETTINGS
# =========================================================================
# Must be processed before ble.sh hooks.

export PAGER="most"

# Call powerline-go configs
if [ -f ~/.powerlineconfig.sh ]; then
  # shellcheck source=/dev/null
  source ~/.powerlineconfig.sh
fi

# =========================================================================
# ALIASES & COMPLETIONS
# =========================================================================

# shellcheck source=/dev/null
test -s ~/.alias && . ~/.alias || true

if [ -f ~/.bash_aliases ]; then
  # shellcheck source=/dev/null
  . ~/.bash_aliases
fi

if [ -f ~/.bash_aliases_local ]; then
  # shellcheck source=/dev/null
  . ~/.bash_aliases_local
fi

# =========================================================================
# BLE.SH FULL ENGINE INITIALIZATION
# =========================================================================
# Starts here, attaches at the end.

# shellcheck source=/dev/null
[[ $- == *i* ]] && source ~/.local/share/blesh/ble.sh --noattach

# This line seals the environment loop and intercepts prompt configurations safely
[[ ${BLE_VERSION-} ]] && ble-attach

# =========================================================================
# PATH
# =========================================================================

export PATH=$PATH:$HOME/go/bin

# =========================================================================
# ADDITIONAL ALIASES
# =========================================================================

alias lzp='lazypodman'
#alias weather='curl -s "wttr.in/Kansas+City,Kansas"'
alias weather='curl -s "wttr.in/Paola,Kansas"'

# =========================================================================
# ZOXIDE
# =========================================================================

eval "$(zoxide init bash)"
# NOTE: alias tp='trash-put' removed — it was a duplicate of
# alias rm='trash-put' in ~/.bash_aliases_local. Use rm instead.

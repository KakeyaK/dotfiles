#!/bin/sh
input=$(cat)

cwd=$(echo "$input" | jq -r '.workspace.current_dir // .cwd // empty')
model=$(echo "$input" | jq -r '.model.display_name // empty')
used=$(echo "$input" | jq -r '.context_window.used_percentage // empty')

# Build context segment
ctx=""
if [ -n "$used" ]; then
  ctx=" | ctx: $(printf '%.0f' "$used")%"
fi

# Build rate limit segment
five=$(echo "$input" | jq -r '.rate_limits.five_hour.used_percentage // empty')
week=$(echo "$input" | jq -r '.rate_limits.seven_day.used_percentage // empty')
limits=""
if [ -n "$five" ]; then
  limits=" | 5h: $(printf '%.0f' "$five")%"
fi
if [ -n "$week" ]; then
  limits="$limits 7d: $(printf '%.0f' "$week")%"
fi

printf '\033[35m%s\033[0m \033[2m%s%s%s\033[0m' "$cwd" "$model" "$ctx" "$limits"

# fish completion for dml-nexus
# Generated for DML Nexus v0.1.0
# Place in: ~/.config/fish/completions/dml-nexus.fish

# Main command completion
complete -c dml-nexus -n "__fish_use_subcommand" -l version -d 'Show version'
complete -c dml-nexus -n "__fish_use_subcommand" -l help -d 'Show help'
complete -c dml-nexus -n "__fish_use_subcommand" -s v -l verbose -d 'Enable verbose output'
complete -c dml-nexus -n "__fish_use_subcommand" -l debug -d 'Enable debug mode'
complete -c dml-nexus -n "__fish_use_subcommand" -s o -l output -d 'Output format' -r -f -a 'table json jsonl csv plain'
complete -c dml-nexus -n "__fish_use_subcommand" -s p -l profile -d 'Profile name' -r
complete -c dml-nexus -n "__fish_use_subcommand" -l config -d 'Config file' -r -F
complete -c dml-nexus -n "__fish_use_subcommand" -l no-color -d 'Disable color output'

# Subcommands
complete -c dml-nexus -n "__fish_use_subcommand" -a task -d 'Task management'
complete -c dml-nexus -n "__fish_use_subcommand" -a workflow -d 'Workflow management'
complete -c dml-nexus -n "__fish_use_subcommand" -a ai -d 'AI commands'
complete -c dml-nexus -n "__fish_use_subcommand" -a profile -d 'Profile management'
complete -c dml-nexus -n "__fish_use_subcommand" -a plugin -d 'Plugin management'
complete -c dml-nexus -n "__fish_use_subcommand" -a config -d 'Configuration'
complete -c dml-nexus -n "__fish_use_subcommand" -a system -d 'System maintenance'
complete -c dml-nexus -n "__fish_use_subcommand" -a storage -d 'Storage management'
complete -c dml-nexus -n "__fish_use_subcommand" -a notify -d 'Notifications'
complete -c dml-nexus -n "__fish_use_subcommand" -a compliance -d 'Compliance'
complete -c dml-nexus -n "__fish_use_subcommand" -a init -d 'Initialize'
complete -c dml-nexus -n "__fish_use_subcommand" -a help -d 'Show help'

# Task subcommands
complete -c dml-nexus -n "__fish_seen_subcommand_from task" -a add -d 'Add task'
complete -c dml-nexus -n "__fish_seen_subcommand_from task" -a run -d 'Run task'
complete -c dml-nexus -n "__fish_seen_subcommand_from task" -a list -d 'List tasks'
complete -c dml-nexus -n "__fish_seen_subcommand_from task" -a remove -d 'Remove task'
complete -c dml-nexus -n "__fish_seen_subcommand_from task" -a edit -d 'Edit task'
complete -c dml-nexus -n "__fish_seen_subcommand_from task" -a info -d 'Task info'
complete -c dml-nexus -n "__fish_seen_subcommand_from task" -a pause -d 'Pause task'
complete -c dml-nexus -n "__fish_seen_subcommand_from task" -a resume -d 'Resume task'

# Workflow subcommands
complete -c dml-nexus -n "__fish_seen_subcommand_from workflow" -a create -d 'Create workflow'
complete -c dml-nexus -n "__fish_seen_subcommand_from workflow" -a run -d 'Run workflow'
complete -c dml-nexus -n "__fish_seen_subcommand_from workflow" -a list -d 'List workflows'
complete -c dml-nexus -n "__fish_seen_subcommand_from workflow" -a show -d 'Show workflow'
complete -c dml-nexus -n "__fish_seen_subcommand_from workflow" -a delete -d 'Delete workflow'
complete -c dml-nexus -n "__fish_seen_subcommand_from workflow" -a validate -d 'Validate workflow'
complete -c dml-nexus -n "__fish_seen_subcommand_from workflow" -a visualize -d 'Visualize workflow'

# AI subcommands
complete -c dml-nexus -n "__fish_seen_subcommand_from ai" -a config -d 'Configure AI'
complete -c dml-nexus -n "__fish_seen_subcommand_from ai" -a route -d 'Route prompt'
complete -c dml-nexus -n "__fish_seen_subcommand_from ai" -a optimize -d 'Optimize'
complete -c dml-nexus -n "__fish_seen_subcommand_from ai" -a refactor -d 'Refactor'
complete -c dml-nexus -n "__fish_seen_subcommand_from ai" -a audit -d 'Security audit'
complete -c dml-nexus -n "__fish_seen_subcommand_from ai" -a explain -d 'Explain'
complete -c dml-nexus -n "__fish_seen_subcommand_from ai" -a generate -d 'Generate'
complete -c dml-nexus -n "__fish_seen_subcommand_from ai" -a processors -d 'List processors'

# Profile subcommands
complete -c dml-nexus -n "__fish_seen_subcommand_from profile" -a create -d 'Create profile'
complete -c dml-nexus -n "__fish_seen_subcommand_from profile" -a switch -d 'Switch profile'
complete -c dml-nexus -n "__fish_seen_subcommand_from profile" -a list -d 'List profiles'
complete -c dml-nexus -n "__fish_seen_subcommand_from profile" -a show -d 'Show profile'
complete -c dml-nexus -n "__fish_seen_subcommand_from profile" -a delete -d 'Delete profile'

# Plugin subcommands
complete -c dml-nexus -n "__fish_seen_subcommand_from plugin" -a install -d 'Install plugin'
complete -c dml-nexus -n "__fish_seen_subcommand_from plugin" -a uninstall -d 'Uninstall plugin'
complete -c dml-nexus -n "__fish_seen_subcommand_from plugin" -a enable -d 'Enable plugin'
complete -c dml-nexus -n "__fish_seen_subcommand_from plugin" -a disable -d 'Disable plugin'
complete -c dml-nexus -n "__fish_seen_subcommand_from plugin" -a list -d 'List plugins'
complete -c dml-nexus -n "__fish_seen_subcommand_from plugin" -a info -d 'Plugin info'

# Config subcommands
complete -c dml-nexus -n "__fish_seen_subcommand_from config" -a show -d 'Show config'
complete -c dml-nexus -n "__fish_seen_subcommand_from config" -a set -d 'Set config'
complete -c dml-nexus -n "__fish_seen_subcommand_from config" -a get -d 'Get config'
complete -c dml-nexus -n "__fish_seen_subcommand_from config" -a list -d 'List keys'
complete -c dml-nexus -n "__fish_seen_subcommand_from config" -a export -d 'Export config'
complete -c dml-nexus -n "__fish_seen_subcommand_from config" -a validate -d 'Validate config'

# System subcommands
complete -c dml-nexus -n "__fish_seen_subcommand_from system" -a doctor -d 'System doctor'
complete -c dml-nexus -n "__fish_seen_subcommand_from system" -a update -d 'Check updates'
complete -c dml-nexus -n "__fish_seen_subcommand_from system" -a cleanup -d 'Cleanup'
complete -c dml-nexus -n "__fish_seen_subcommand_from system" -a info -d 'System info'
complete -c dml-nexus -n "__fish_seen_subcommand_from system" -a completion -d 'Completion'

# Storage subcommands
complete -c dml-nexus -n "__fish_seen_subcommand_from storage" -a info -d 'Storage info'
complete -c dml-nexus -n "__fish_seen_subcommand_from storage" -a migrate -d 'Migrate'
complete -c dml-nexus -n "__fish_seen_subcommand_from storage" -a cleanup -d 'Storage cleanup'
complete -c dml-nexus -n "__fish_seen_subcommand_from storage" -a backup -d 'Backup'
complete -c dml-nexus -n "__fish_seen_subcommand_from storage" -a restore -d 'Restore'

# Notify subcommands
complete -c dml-nexus -n "__fish_seen_subcommand_from notify" -a setup -d 'Setup notification'
complete -c dml-nexus -n "__fish_seen_subcommand_from notify" -a test -d 'Test notification'
complete -c dml-nexus -n "__fish_seen_subcommand_from notify" -a send -d 'Send notification'

# Compliance subcommands
complete -c dml-nexus -n "__fish_seen_subcommand_from compliance" -a report -d 'Generate report'
complete -c dml-nexus -n "__fish_seen_subcommand_from compliance" -a export -d 'Export logs'
complete -c dml-nexus -n "__fish_seen_subcommand_from compliance" -a audit -d 'Run audit'

# Alias completion
complete -c dmln -f -a "(complete -C 'dml-nexus')"

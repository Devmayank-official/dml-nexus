#zsh completion for dml-nexus
# Generated for DML Nexus v0.1.0
# Place in: /usr/local/share/zsh/site-functions/ or ~/.zsh/completion/

_dml-nexus() {
    local -a commands
    local -a task_cmds
    local -a workflow_cmds
    local -a ai_cmds
    local -a profile_cmds
    local -a plugin_cmds
    local -a config_cmds
    local -a system_cmds
    local -a storage_cmds
    local -a notify_cmds
    local -a compliance_cmds
    
    # Main commands
    commands=(
        'task:Task management commands'
        'workflow:Workflow management commands'
        'ai:AI-powered commands'
        'profile:Profile management commands'
        'plugin:Plugin management commands'
        'config:Configuration management commands'
        'system:System maintenance commands'
        'storage:Storage management commands'
        'notify:Notification management commands'
        'compliance:Compliance and audit commands'
        'init:Initialize DML Nexus'
        'help:Show help'
    )
    
    # Task subcommands
    task_cmds=(
        'add:Add a new task'
        'run:Run a task'
        'list:List all tasks'
        'remove:Remove a task'
        'edit:Edit an existing task'
        'info:Show task details'
        'pause:Pause a running task'
        'resume:Resume a paused task'
    )
    
    # Workflow subcommands
    workflow_cmds=(
        'create:Create a workflow'
        'run:Execute a workflow'
        'list:List all workflows'
        'show:Show workflow details'
        'delete:Delete a workflow'
        'validate:Validate a workflow file'
        'visualize:Visualize workflow'
    )
    
    # AI subcommands
    ai_cmds=(
        'config:Configure AI provider'
        'route:Route prompt to AI'
        'optimize:Get optimization suggestions'
        'refactor:Get refactoring suggestions'
        'audit:Security audit'
        'explain:Explain concept'
        'generate:Generate code'
        'processors:List AI processors'
    )
    
    # Profile subcommands
    profile_cmds=(
        'create:Create a profile'
        'switch:Switch active profile'
        'list:List all profiles'
        'show:Show profile details'
        'delete:Delete a profile'
    )
    
    # Plugin subcommands
    plugin_cmds=(
        'install:Install a plugin'
        'uninstall:Uninstall a plugin'
        'enable:Enable a plugin'
        'disable:Disable a plugin'
        'list:List installed plugins'
        'info:Show plugin details'
    )
    
    # Config subcommands
    config_cmds=(
        'show:Show configuration'
        'set:Set configuration value'
        'get:Get configuration value'
        'list:List all keys'
        'export:Export configuration'
        'validate:Validate configuration'
    )
    
    # System subcommands
    system_cmds=(
        'doctor:Check system health'
        'update:Check for updates'
        'cleanup:Clean up files'
        'info:Show system info'
        'completion:Generate completion'
    )
    
    # Storage subcommands
    storage_cmds=(
        'info:Show storage info'
        'migrate:Run migrations'
        'cleanup:Clean up storage'
        'backup:Create backup'
        'restore:Restore backup'
    )
    
    # Notify subcommands
    notify_cmds=(
        'setup:Setup notification'
        'test:Test notification'
        'send:Send notification'
    )
    
    # Compliance subcommands
    compliance_cmds=(
        'report:Generate report'
        'export:Export audit logs'
        'audit:Run audit'
    )
    
    # Global options
    _arguments -C \
        '--version[Show version]' \
        '--help[Show help]' \
        '(-v --verbose)--verbose[Enable verbose output]' \
        '--debug[Enable debug mode]' \
        '(-o --output)--output:[Output format]: :(table json jsonl csv plain)' \
        '(-p --profile)--profile:[Profile name]:' \
        '--config:[Config file path]:_files' \
        '--no-color[Disable color output]' \
        '*:: :->subcmds'
    
    case $state in
        subcmds)
            case $words[1] in
                task)
                    _describe 'task commands' task_cmds
                    ;;
                workflow)
                    _describe 'workflow commands' workflow_cmds
                    ;;
                ai)
                    _describe 'ai commands' ai_cmds
                    ;;
                profile)
                    _describe 'profile commands' profile_cmds
                    ;;
                plugin)
                    _describe 'plugin commands' plugin_cmds
                    ;;
                config)
                    _describe 'config commands' config_cmds
                    ;;
                system)
                    _describe 'system commands' system_cmds
                    ;;
                storage)
                    _describe 'storage commands' storage_cmds
                    ;;
                notify)
                    _describe 'notify commands' notify_cmds
                    ;;
                compliance)
                    _describe 'compliance commands' compliance_cmds
                    ;;
                *)
                    _describe 'main commands' commands
                    ;;
            esac
            ;;
    esac
}

compdef _dml-nexus dml-nexus
compdef _dml-nexus dmln

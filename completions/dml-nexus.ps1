# PowerShell completion for dml-nexus
# Generated for DML Nexus v0.1.0
# Place in: $PROFILE or run once to install

# Register-ArgumentCompleter for dml-nexus
Register-ArgumentCompleter -Native -CommandName dml-nexus -ScriptBlock {
    param($wordToComplete, $commandAst, $cursorPosition)
    
    $commands = @(
        'task',
        'workflow',
        'ai',
        'profile',
        'plugin',
        'config',
        'system',
        'storage',
        'notify',
        'compliance',
        'init',
        'help'
    )
    
    $options = @(
        '--version',
        '--help',
        '-v',
        '--verbose',
        '--debug',
        '-o',
        '--output',
        '-p',
        '--profile',
        '--config',
        '--no-color'
    )
    
    $outputFormats = @('table', 'json', 'jsonl', 'csv', 'plain')
    
    # Get current command parts
    $commandElements = $commandAst.CommandElements
    $commandCount = $commandElements.Count
    
    # If completing main command
    if ($commandCount -eq 1) {
        $commands + $options | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
            [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)
        }
        return
    }
    
    # Get subcommand
    $subcommand = $commandElements[1].Value
    
    # Task subcommands
    if ($subcommand -eq 'task') {
        $taskCommands = @('add', 'run', 'list', 'remove', 'edit', 'info', 'pause', 'resume')
        $taskOptions = @('--dry-run', '-t', '--timeout', '--notify', '--force', '-f', '-c', '--cmd', '-d', '--description', '--cwd', '-e', '--env', '-r', '--retries', '--parallel', '--depends-on')
        
        if ($commandCount -eq 2) {
            $taskCommands + $taskOptions | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
                [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)
            }
        }
        return
    }
    
    # Workflow subcommands
    if ($subcommand -eq 'workflow') {
        $workflowCommands = @('create', 'run', 'list', 'show', 'delete', 'validate', 'visualize')
        $workflowOptions = @('--dry-run', '--step', '-v', '--variable', '--notify', '--force', '-f', '-n', '--name', '-d', '--description', '-o', '--output')
        
        if ($commandCount -eq 2) {
            $workflowCommands + $workflowOptions | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
                [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)
            }
        }
        return
    }
    
    # AI subcommands
    if ($subcommand -eq 'ai') {
        $aiCommands = @('config', 'route', 'optimize', 'refactor', 'audit', 'explain', 'generate', 'processors')
        $aiOptions = @('--provider', '--model', '--api-key', '--set', '--show', '--reset')
        
        if ($commandCount -eq 2) {
            $aiCommands + $aiOptions | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
                [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)
            }
        }
        return
    }
    
    # Profile subcommands
    if ($subcommand -eq 'profile') {
        $profileCommands = @('create', 'switch', 'list', 'show', 'delete')
        $profileOptions = @('-t', '--type', '--env', '--description', '--force', '-f')
        
        if ($commandCount -eq 2) {
            $profileCommands + $profileOptions | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
                [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)
            }
        }
        return
    }
    
    # Plugin subcommands
    if ($subcommand -eq 'plugin') {
        $pluginCommands = @('install', 'uninstall', 'enable', 'disable', 'list', 'info')
        $pluginOptions = @('--local', '--name', '--force', '-f')
        
        if ($commandCount -eq 2) {
            $pluginCommands + $pluginOptions | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
                [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)
            }
        }
        return
    }
    
    # Config subcommands
    if ($subcommand -eq 'config') {
        $configCommands = @('show', 'set', 'get', 'list', 'export', 'validate')
        $configOptions = @('--secret', '-f', '--format')
        
        if ($commandCount -eq 2) {
            $configCommands + $configOptions | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
                [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)
            }
        }
        return
    }
    
    # System subcommands
    if ($subcommand -eq 'system') {
        $systemCommands = @('doctor', 'update', 'cleanup', 'info', 'completion')
        $systemOptions = @('-o', '--output', '-v', '--verbose', '--check', '--force', '-f', '--dry-run', '--logs', '--cache', '-s', '--shell')
        
        if ($commandCount -eq 2) {
            $systemCommands + $systemOptions | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
                [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)
            }
        }
        return
    }
    
    # Storage subcommands
    if ($subcommand -eq 'storage') {
        $storageCommands = @('info', 'migrate', 'cleanup', 'backup', 'restore')
        $storageOptions = @('--force', '-f', '--dry-run')
        
        if ($commandCount -eq 2) {
            $storageCommands + $storageOptions | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
                [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)
            }
        }
        return
    }
    
    # Notify subcommands
    if ($subcommand -eq 'notify') {
        $notifyCommands = @('setup', 'test', 'send')
        $notifyOptions = @('--telegram-token', '--telegram-chat-id', '--message', '-m')
        
        if ($commandCount -eq 2) {
            $notifyCommands + $notifyOptions | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
                [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)
            }
        }
        return
    }
    
    # Compliance subcommands
    if ($subcommand -eq 'compliance') {
        $complianceCommands = @('report', 'export', 'audit')
        $complianceOptions = @('-f', '--format', '--period')
        
        if ($commandCount -eq 2) {
            $complianceCommands + $complianceOptions | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
                [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)
            }
        }
        return
    }
    
    # Default: show options
    $options | Where-Object { $_ -like "$wordToComplete*" } | ForEach-Object {
        [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)
    }
}

# Also register for alias 'dmln'
Register-ArgumentCompleter -Native -CommandName dmln -ScriptBlock {
    param($wordToComplete, $commandAst, $cursorPosition)
    
    # Delegate to dml-nexus completer
    & $MyInvocation.MyCommand.ScriptBlock $wordToComplete $commandAst $cursorPosition
}

# Installation helper function
function Install-DmlNexusCompletion {
    <#
    .SYNOPSIS
        Install DML Nexus PowerShell completion
    .DESCRIPTION
        Installs PowerShell completion for DML Nexus CLI
    .EXAMPLE
        Install-DmlNexusCompletion
    #>
    
    $completionScriptPath = $PSScriptRoot + '\dml-nexus.ps1'
    
    # Add to profile if not already present
    $profileContent = Get-Content $PROFILE -Raw -ErrorAction SilentlyContinue
    if ($profileContent -notlike "*$completionScriptPath*") {
        $completionLine = ". '$completionScriptPath'"
        Add-Content -Path $PROFILE -Value $completionLine -Force
        Write-Host "✅ Completion added to profile: $PROFILE" -ForegroundColor Green
    } else {
        Write-Host "✅ Completion already in profile" -ForegroundColor Green
    }
    
    # Reload profile
    . $PROFILE
    
    Write-Host "✅ DML Nexus PowerShell completion installed!" -ForegroundColor Green
    Write-Host "Restart PowerShell or run: . `$PROFILE" -ForegroundColor Yellow
}

# Export installation function
Export-ModuleMember -Function Install-DmlNexusCompletion

# Auto-install if run directly
if ($MyInvocation.ScriptName -like "*$PSCommandPath") {
    Install-DmlNexusCompletion
}

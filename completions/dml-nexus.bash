# bash completion for dml-nexus
# Generated for DML Nexus v0.1.0
# Place in: /etc/bash_completion.d/dml-nexus or ~/.bash_completion

_dml_nexus_completion() {
    local cur prev opts cmd
    COMPREPLY=()
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"
    
    # Get all commands
    if [[ ${COMP_CWORD} -eq 1 ]]; then
        opts="task workflow ai profile plugin config system storage notify compliance init help --version --help --verbose --debug --output --profile --config --no-color"
        COMPREPLY=( $(compgen -W "${opts}" -- ${cur}) )
        return 0
    fi
    
    # Get subcommands
    cmd="${COMP_WORDS[1]}"
    case "${cmd}" in
        task)
            if [[ ${COMP_CWORD} -eq 2 ]]; then
                opts="add run list remove edit info pause resume help"
                COMPREPLY=( $(compgen -W "${opts}" -- ${cur}) )
                return 0
            fi
            ;;
        workflow)
            if [[ ${COMP_CWORD} -eq 2 ]]; then
                opts="create run list show delete validate visualize help"
                COMPREPLY=( $(compgen -W "${opts}" -- ${cur}) )
                return 0
            fi
            ;;
        ai)
            if [[ ${COMP_CWORD} -eq 2 ]]; then
                opts="config route optimize refactor audit explain generate processors help"
                COMPREPLY=( $(compgen -W "${opts}" -- ${cur}) )
                return 0
            fi
            ;;
        profile)
            if [[ ${COMP_CWORD} -eq 2 ]]; then
                opts="create switch list show delete help"
                COMPREPLY=( $(compgen -W "${opts}" -- ${cur}) )
                return 0
            fi
            ;;
        plugin)
            if [[ ${COMP_CWORD} -eq 2 ]]; then
                opts="install uninstall enable disable list info help"
                COMPREPLY=( $(compgen -W "${opts}" -- ${cur}) )
                return 0
            fi
            ;;
        config)
            if [[ ${COMP_CWORD} -eq 2 ]]; then
                opts="show set get list export validate help"
                COMPREPLY=( $(compgen -W "${opts}" -- ${cur}) )
                return 0
            fi
            ;;
        system)
            if [[ ${COMP_CWORD} -eq 2 ]]; then
                opts="doctor update cleanup info completion help"
                COMPREPLY=( $(compgen -W "${opts}" -- ${cur}) )
                return 0
            fi
            ;;
        storage)
            if [[ ${COMP_CWORD} -eq 2 ]]; then
                opts="info migrate cleanup backup restore help"
                COMPREPLY=( $(compgen -W "${opts}" -- ${cur}) )
                return 0
            fi
            ;;
        notify)
            if [[ ${COMP_CWORD} -eq 2 ]]; then
                opts="setup test send help"
                COMPREPLY=( $(compgen -W "${opts}" -- ${cur}) )
                return 0
            fi
            ;;
        compliance)
            if [[ ${COMP_CWORD} -eq 2 ]]; then
                opts="report export audit help"
                COMPREPLY=( $(compgen -W "${opts}" -- ${cur}) )
                return 0
            fi
            ;;
    esac
    
    # Default options
    opts="--version --help --verbose --debug --output --profile --config --no-color"
    COMPREPLY=( $(compgen -W "${opts}" -- ${cur}) )
}

complete -F _dml_nexus_completion dml-nexus
complete -F _dml_nexus_completion dmln

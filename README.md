# Multi-Agent Research System

## Overview
A locally-hosted Multi-Agent System that automates research and content creation using 4 specialized AI agents.

## Agents
1. **Research Agent** - Gathers information from web and databases
2. **Analysis Agent** - Analyzes findings and identifies patterns
3. **Content Agent** - Creates structured content from research
4. **Review Agent** - Reviews quality and provides feedback

## Setup

### 1. Install Ollama
```bash
curl -fsSL https://ollama.ai/install.sh | sh
ollama pull llama3.2:3b
ollama pull qwen2.5:3b
ollama pull phi3:mini
#!/usr/bin/env python3
"""
Multi-Agent Research System - Main Entry Point

This system implements a multi-agent system with 4 agents:
1. Research Agent - Gathers information
2. Analysis Agent - Analyzes findings
3. Content Agent - Creates content
4. Review Agent - Reviews quality

All agents run locally using Ollama SLMs.
"""

import asyncio
import sys
import argparse
from datetime import datetime
from agents.orchestrator import MultiAgentOrchestrator


async def main():
    parser = argparse.ArgumentParser(
        description="Multi-Agent Research System - Automate research and content creation"
    )
    parser.add_argument("topic", type=str, help="Topic to research")
    parser.add_argument("--query", type=str, help="Specific research query (default: topic)")
    parser.add_argument("--log-dir", type=str, default="./logs", help="Directory for logs")
    
    args = parser.parse_args()
    
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║     Multi-Agent Research System - CTSE Assignment 2         ║
    ║                                                              ║
    ║   4 Agents: Researcher → Analyst → Content → Reviewer       ║
    ║   Local SLMs via Ollama | Zero Cloud Cost                   ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    # Initialize orchestrator
    orchestrator = MultiAgentOrchestrator(log_dir=args.log_dir)
    
    # Run the multi-agent workflow
    result = await orchestrator.run(
        topic=args.topic,
        research_query=args.query or args.topic
    )
    
    # Display results
    if result["success"]:
        print("\n" + "="*60)
        print("✅ RESEARCH COMPLETED SUCCESSFULLY")
        print("="*60)
        print(f"Session ID: {result['session_id']}")
        print(f"Topic: {result['topic']}")
        print(f"Duration: {result['duration_seconds']:.2f} seconds")
        print(f"Review Score: {result['review_score']}/10")
        print("\n📄 Final Content Preview:")
        print("-"*40)
        print(result["final_content"][:500])
        if len(result["final_content"]) > 500:
            print("... (truncated)")
        print("-"*40)
        print(f"\n📁 Full results saved to: {args.log_dir}/")
    else:
        print("\n❌ RESEARCH FAILED")
        print(f"Error: {result.get('error', 'Unknown error')}")
        print(f"Failed at agent: {result.get('failed_agent', 'Unknown')}")
    
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
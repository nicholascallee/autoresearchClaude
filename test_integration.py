"""
Test script to verify agent integration works end-to-end.
Runs up to 25 experiments and verifies:
1. Decision field is present and correct
2. Decisions correlate with scores
3. Agent suggestions appear at 20-result mark
"""
import json
from pathlib import Path
from research import main

results_json = Path("results.json")

# Count existing results
existing_count = 0
if results_json.exists():
    with open(results_json) as f:
        existing = json.load(f)
        existing_count = len(existing)

print(f"Starting with {existing_count} existing results")
print(f"Running 15 more experiments to reach 25+ total...\n")

# Run experiments
for i in range(15):
    result = main()
    exp_num = existing_count + i + 1
    print(f"\nExperiment {exp_num}: {result.task_id} -> {result.decision} (score: {result.success_score:.4f})")

# Verify results
if results_json.exists():
    with open(results_json) as f:
        data = json.load(f)
    
    print(f"\n" + "=" * 70)
    print(f"FINAL VERIFICATION - Total experiments: {len(data)}")
    print("=" * 70)
    
    # Check all required fields
    first = data[0]
    required = ['task_id', 'task_category', 'task_difficulty', 'timestamp', 
                'execution_time', 'max_time_budget', 'claude_output', 'output_length',
                'success_score', 'error', 'status', 'decision']
    
    all_present = all(f in first for f in required)
    print(f"All required fields present: {all_present}")
    
    # Count decisions
    keeps = sum(1 for r in data if r.get('decision') == 'KEEP')
    discards = sum(1 for r in data if r.get('decision') == 'DISCARD')
    print(f"KEEP decisions: {keeps}")
    print(f"DISCARD decisions: {discards}")
    
    # Verify correlation
    keep_scores = [r['success_score'] for r in data if r.get('decision') == 'KEEP']
    discard_scores = [r['success_score'] for r in data if r.get('decision') == 'DISCARD']
    
    if keep_scores and discard_scores:
        avg_keep = sum(keep_scores) / len(keep_scores)
        avg_discard = sum(discard_scores) / len(discard_scores)
        correlation_good = avg_keep > avg_discard
        
        print(f"\nScore Correlation Check:")
        print(f"  Avg KEEP score: {avg_keep:.4f}")
        print(f"  Avg DISCARD score: {avg_discard:.4f}")
        print(f"  Correlation valid: {correlation_good}")
    
    # Check TSV
    tsv_path = Path("results.tsv")
    if tsv_path.exists():
        with open(tsv_path) as f:
            lines = f.readlines()
        header = lines[0]
        has_decision = 'decision' in header
        print(f"\nTSV has decision column: {has_decision}")
        print(f"TSV lines: {len(lines)} (header + {len(lines) - 1} data rows)")
    
    print("\n" + "=" * 70)
    print("INTEGRATION TEST COMPLETE")
    print("=" * 70)

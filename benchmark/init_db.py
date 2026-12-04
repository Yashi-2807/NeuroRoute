"""Create benchmark-only MySQL tables without touching live telemetry tables."""
from benchmark.storage import initialize_benchmark_tables

if __name__ == "__main__":
    initialize_benchmark_tables()
    print("Benchmark tables created/verified: benchmark_experiments, benchmark_results")

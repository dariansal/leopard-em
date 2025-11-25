import argparse
from leopard_em.pydantic_models.managers import ConstrainedSearchManager

def main():
    YAML_CONFIG_PATH = "constrained.yaml" 


    parser = argparse.ArgumentParser(description="Run Leopard-EM constrained search (60S→40S).")

    parser.add_argument("-b", "--batch-size", type=int, default=55, help="Orientation batch size")

    args = parser.parse_args()

    # Load config and run
    cs = ConstrainedSearchManager.from_yaml(YAML_CONFIG_PATH)  

    #1 false positive allowed for every 200 true particles
    cs.run_constrained_search(
        output_dataframe_path="constrained40Sresults.csv",
        false_positives=0.005,
        orientation_batch_size=args.batch_size,
    )

if __name__ == "__main__":  # keep this guard for proper multiprocessing/GPU behavior
    main()
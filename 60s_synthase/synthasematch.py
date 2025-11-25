import argparse
from leopard_em.pydantic_models.managers import MatchTemplateManager


ORIENTATION_BATCH_SIZE = 55  # larger values may run faster


def parse_args():
    parser = argparse.ArgumentParser(
        description="Run match-template on a specific micrograph."
    )
    parser.add_argument("--micrograph_num", type=int, required=True)

    return parser.parse_args()


def main(micrograph_num = 1):
    """Main function to run the match template program."""
    # Build YAML/CSV names based on the micrograph number
    yaml_config_path = f"config/synthase-{micrograph_num}.yaml"
    csv_output_path = f"synthase-{micrograph_num}.csv"

    mt_manager = MatchTemplateManager.from_yaml(yaml_config_path)
    mt_manager.run_match_template(ORIENTATION_BATCH_SIZE)

    df = mt_manager.results_to_dataframe(locate_peaks_kwargs={"false_positives": 1.0})
    df.to_csv(csv_output_path)


# NOTE: invoking from `if __name__ == "__main__"` is necessary
# for proper multiprocessing/GPU-distribution behavior
if __name__ == "__main__":
    args = parse_args()
    main(args.micrograph_num)

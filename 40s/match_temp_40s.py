from leopard_em.pydantic_models.managers import MatchTemplateManager

YAML_CONFIG_PATH = "40Sunconstrained.yaml"  # line 3
ORIENTATION_BATCH_SIZE = 55  # larger values may run faster


def main():
    """Main function to run the match template program."""
    mt_manager = MatchTemplateManager.from_yaml(YAML_CONFIG_PATH)
    mt_manager.run_match_template(ORIENTATION_BATCH_SIZE)
    df = mt_manager.results_to_dataframe(locate_peaks_kwargs={"false_positives": 1.0})
    df.to_csv("unconstrained_results_match_template_40S.csv")  # line 12


# NOTE: invoking from `if __name__ == "__main__"` is necessary
# for proper multiprocessing/GPU-distribution behavior
if __name__ == "__main__":
    main()
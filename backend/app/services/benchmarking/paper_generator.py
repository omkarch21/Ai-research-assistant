from app.schemas.benchmark import BenchmarkResultsResponse, IEEEPaperResponse


class IEEEPaperGenerator:
    """Generates publication-ready IEEE conference paper manuscript and LaTeX tables grounded in actual results."""

    @staticmethod
    def generate_ieee_manuscript(results: BenchmarkResultsResponse) -> IEEEPaperResponse:
        title = (
            "Empirical Evaluation of a Reusable Structured Prompting Framework "
            "for Automated Scientific Literature Analysis"
        )
        authors = "Alex Rivera, Research Engineering Team"

        proposed = next(
            (b for b in results.baseline_performances if "Proposed" in b.method_name),
            results.baseline_performances[-1] if results.baseline_performances else None,
        )

        if proposed:
            acc_str = f"{proposed.accuracy_score:.1f}%"
            schema_str = f"{proposed.schema_adherence_score:.1f}%"
            struct_str = f"{proposed.structural_reliability_score:.1f}%"
            halluc_str = f"{proposed.hallucination_rate:.1f}%"
            rougel_str = f"{proposed.rouge_l:.4f}"
        else:
            acc_str = schema_str = struct_str = halluc_str = rougel_str = "N/A"

        stat_summary = ""
        if results.statistical_analysis:
            s0 = results.statistical_analysis[0]
            stat_summary = (
                f" with {s0.metric_name} difference {s0.mean_difference:+.2f} "
                f"(t={s0.t_statistic:.2f}, p={s0.p_value:.6f})"
            )

        abstract = (
            "The rapid acceleration of scientific literature demands robust, automated tools for "
            "information extraction, comparative synthesis, and gap discovery. However, traditional "
            "Large Language Model (LLM) prompting techniques suffer from schema drift, format inconsistency, "
            "and hallucination risks. In this paper, we present an empirical evaluation comparing our proposed "
            "Reusable Structured Prompting Framework against four baseline prompting strategies (Zero-Shot, "
            "Basic, Chain-of-Thought, and Few-Shot) across a "
            f"{results.total_papers_evaluated}-paper ground-truth corpus spanning "
            f"{len(results.domains_covered)} Computer Science domains. "
            f"Experimental results demonstrate that the proposed framework achieves {acc_str} Accuracy, "
            f"{schema_str} Schema Adherence, {struct_str} Structural Reliability, {rougel_str} ROUGE-L, "
            f"and {halluc_str} Hallucination Rate{stat_summary}."
        )

        sec_intro = (
            "Scientific researchers spend substantial effort parsing prior literature, constructing "
            "comparative matrices, and verifying technical claims. While LLMs offer promising automated synthesis capabilities, "
            "informal natural language prompting often fails in production due to unstructured output variations. "
            "To solve this challenge, we engineer an Object-Oriented, Pydantic-validated Reusable Structured Prompting Framework."
        )

        sec_methodology = (
            f"Our benchmarking framework evaluates 5 distinct prompting approaches on {results.total_papers_evaluated} research papers with "
            "ground-truth annotations: (1) Zero-Shot, (2) Basic, (3) Chain-of-Thought (CoT), (4) Few-Shot, and (5) Proposed "
            "Reusable Structured Framework. Automated evaluation measures Precision, Recall, F1 Score, ROUGE-1/2/L, "
            "Schema Adherence Score, Structural Reliability, Latency, Token Usage, and Estimated Cost."
        )

        # Build IEEE Performance Table LaTeX code dynamically
        latex_table = (
            "\\begin{table*}[t]\n"
            "\\centering\n"
            f"\\caption{{Performance Comparison Across Baseline Prompting Strategies (N={results.total_papers_evaluated} Papers)}}\n"
            "\\label{tab:benchmark_results}\n"
            "\\begin{tabular}{|l|c|c|c|c|c|c|c|}\n"
            "\\hline\n"
            "\\textbf{Prompting Strategy} & \\textbf{Acc (\\%)} & \\textbf{Schema (\\%)} & \\textbf{Struct (\\%)} & \\textbf{F1} & \\textbf{ROUGE-L} & \\textbf{Halluc (\\%)} & \\textbf{Cost (\\$)} \\\\\n"
            "\\hline\n"
        )

        for b in results.baseline_performances:
            latex_table += (
                f"{b.method_name} & {b.accuracy_score:.1f} & {b.schema_adherence_score:.1f} & "
                f"{b.structural_reliability_score:.1f} & {b.f1_score:.4f} & {b.rouge_l:.4f} & "
                f"{b.hallucination_rate:.1f} & {b.estimated_cost_usd:.4f} \\\\\n"
            )

        latex_table += "\\hline\n\\end{tabular}\n\\end{table*}\n"

        # Build Statistical Significance LaTeX table
        stats_table = ""
        if results.statistical_analysis:
            stats_table = (
                "\n\\begin{table}[t]\n"
                "\\centering\n"
                "\\caption{Paired Statistical Significance vs. Best Baseline}\n"
                "\\label{tab:stat_sig}\n"
                "\\begin{tabular}{|l|c|c|c|c|}\n"
                "\\hline\n"
                "\\textbf{Metric} & \\textbf{Diff} & \\textbf{t-stat} & \\textbf{p-value} & \\textbf{Sig.} \\\\\n"
                "\\hline\n"
            )
            for s in results.statistical_analysis:
                sig_flag = "Yes" if s.is_statistically_significant else "No"
                stats_table += (
                    f"{s.metric_name} & {s.mean_difference:+.2f} & {s.t_statistic:.2f} & "
                    f"{s.p_value:.6f} & {sig_flag} \\\\\n"
                )
            stats_table += "\\hline\n\\end{tabular}\n\\end{table}\n"

        sec_results = (
            f"Experimental findings across {results.total_papers_evaluated} ground-truth annotated papers indicate "
            f"that the Proposed Framework achieves an overall win rate of {results.overall_win_rate_percentage:.1f}% "
            f"with {acc_str} Accuracy and {schema_str} Schema Adherence."
        )
        if stat_summary:
            sec_results += f" Statistical hypothesis testing shows{stat_summary}."

        sec_conclusion = (
            f"The proposed Reusable Structured Prompting Framework establishes a reproducible benchmark for automated "
            f"scientific document analysis, achieving {schema_str} schema adherence and {struct_str} structural reliability "
            f"across {results.total_papers_evaluated} multi-domain papers."
        )

        full_latex_code = (
            f"\\documentclass[conference]{{IEEEtran}}\n"
            f"\\title{{{title}}}\n"
            f"\\author{{{authors}}}\n"
            f"\\begin{{document}}\n"
            f"\\maketitle\n\n"
            f"\\begin{{abstract}}\n{abstract}\n\\end{{abstract}}\n\n"
            f"\\section{{Introduction}}\n{sec_intro}\n\n"
            f"\\section{{Methodology}}\n{sec_methodology}\n\n"
            f"{latex_table}\n"
            f"{stats_table}\n"
            f"\\section{{Experimental Results}}\n{sec_results}\n\n"
            f"\\section{{Conclusion}}\n{sec_conclusion}\n\n"
            f"\\end{{document}}"
        )

        return IEEEPaperResponse(
            title=title,
            authors=authors,
            abstract=abstract,
            latex_code=full_latex_code,
            sections={
                "Introduction": sec_intro,
                "Methodology": sec_methodology,
                "Experimental Results": sec_results,
                "Conclusion": sec_conclusion,
            },
            ieee_table_latex=latex_table + stats_table,
        )

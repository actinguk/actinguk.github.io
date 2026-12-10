# Acting UK translation smoke benchmark (local only)

This test samples translation risk, not full-site certification or a deadline forecast. No
live site, private data or external inference service is involved. It uses four verified
excerpts from the repository: `guides/actor-calendar/2026-12-10.html` and
`news/glasgow-film-festival-2027-salvation-fight-me-galas.html`.

1. Install the official [llama.cpp CPU release](https://github.com/ggml-org/llama.cpp/releases)
   appropriate to the target machine (verify release attestations/digest where provided).
2. Obtain [Qwen3-4B Q4_K_M GGUF](https://huggingface.co/Qwen/Qwen3-4B-GGUF/blob/main/Qwen3-4B-Q4_K_M.gguf)
   from [Qwen's official Apache-2.0 repository](https://huggingface.co/Qwen/Qwen3-4B-GGUF).
   Record the exact revision SHA and file digest when downloading. No model has been approved for live output yet.
3. Start a loopback-only local server:
   `llama-server -m ./Qwen3-4B-Q4_K_M.gguf --host 127.0.0.1 --port 18766 --parallel 2 -c 4096 -t 4 -ngl 0`
4. Record CPU / cores / RAM and setup time separately. Wait for `curl -f http://127.0.0.1:18766/health`,
   then run `python3 bench.py --parallel 2`. Repeat warm run; record wall time and generation usage for each language.
   `bench.py` disables thinking in the model chat template and also supplies `/no_think`.
5. `results.json` is not proof of correctness. For every locale verify (independently from JSON validity):
   * Calendar announcement is **not a casting**; talks, workshops, networking are all present.
   * ICA is wheelchair accessible; **Erased Tapes is not**, as stated by LSFF.
   * **Neither** premiere is a casting announcement.
   * **Both** galas' tickets go on sale Monday 18 Jan at 10am, **two days before** the full programme; avoid adding timezone or confirmed availability if unstated.
   Compare against the already reviewed calendar p1/p3 and Glasgow paragraphs[3] selections in
   `reviewed-reference-excerpts.json`. Any polarity/date/access/fee error fails unattended publishing for that model.
   Benchmark full target page families and new article queue revisions before extrapolating throughput.

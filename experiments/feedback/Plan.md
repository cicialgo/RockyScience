# When does an observation need to arrive?

Post hoc extension to the six-resonator enumeration. Earlier work reported complete fixed and fully adaptive outcomes and examined eight Sol physics tasks in three rounds. The specific intermediate information patterns and this implementation are new. We already inspected the two winning controllers' first action IDs, overrides and the order of tool use. No model or hidden selection enters this study.

Primary condition: 720 layouts × 9 unknown but fixed two-channel integer offsets. Budget three distinct measurements from the 15 published settings. Keep the original 0.002 bin width, parameters, exact rounding and uniform weighting. Only singleton final bins count as identified, including all unknown offsets. Report the same analysis for no offsets and for each single-channel offset. For sensitivity rerun on widths 0.0005 and 0.005 from the original design. Keep every case.

For each channel assumption and width optimize each of four admissible policies separately under the same exhaustive objective.

- Fixed. Commit to a triple.
- Early. Choose the first, observe it and then commit to both remaining settings.
- Late. Choose two settings before any readings, then select the last from both responses.
- Sequential. Choose each new setting after observing its predecessors.

The primary comparison concerns how much resolving power is lost if measurements can be returned only once during the experiment. Compare the best one-feedback policy, whether early or late, to the sequential optimum. Report all four optima and both intermediate gains over fixed. These are finite counts, not population estimates. Do not assume either one-feedback schedule is generally better. Verify ordering and bounds. Cross-check the primary calculation by a separate recursive computation and verify the published fixed optima. Do not optimize on the sampled live rig.

In an independent local audit, classify each earlier Sol run by whether it made numerical requests before, between and after actual observations. Count accepted uses of the supplied simulator separately. Compare the two PR01 submitted controllers on every possible build. These observations cannot by themselves demonstrate that a particular next action depended on seeing a result. Retain every completed session. Do not score a different task, redefine any endpoint, send new API requests or merge these results with model success rates.

# SWE-Bench runner for CodeMie
Set if utils to test CodeMie with SWE-Bench datasets, such as:

https://huggingface.co/datasets/princeton-nlp/SWE-bench_Lite
https://huggingface.co/datasets/princeton-nlp/SWE-bench

## Inference

`run_codemie.py` python script is designed to run inference on a dataset using CodeMie API. 

For instance, to run this script on SWE-bench with SWE-bench_Lite dataset you can run the following command:
```bash
run_codemie.py --dataset_name_or_path princeton-nlp/SWE-bench_Lite --output_dir ./output 
```

It will produce results file with predictions in the `output_dir` which can be evaluated using SWE-Bench

You can also specify further options:

- `--split`: To specify the dataset split to use (default is "dev").
- `--shard_id` and `--num_shards`: To process only a shard of the data.
- `--create_indexes`: To allow creating index for instance if it doesn's exist. If not set, instances without index will be skipped.

## Evaluation

For evaluation use standard SWE-Bench tools https://github.com/princeton-nlp/SWE-bench/blob/main/swebench/harness/README.md
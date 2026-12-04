#!/usr/bin/env bash

./bed2vcf.py

./download_reference.sh

./combine_vcf.sh

./get_samples.sh

./truvari_merge.sh

./get_merged_svs.py

./hist_del_sample_count.py

./vcf2query.py

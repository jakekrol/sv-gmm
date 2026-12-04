#!/usr/bin/env bash

bcftools query --format "%ID\n" all_dels.vcf.gz | cut -f 1 -d'_' | sort | uniq \
    > samples.txt
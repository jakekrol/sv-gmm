#!/usr/bin/env python3
import argparse
import csv
from cyvcf2 import VCF
import re

parser=argparse.ArgumentParser()
parser.add_argument("--input",default="merged_dels-recommended-multi_sample.vcf")
parser.add_argument("--output",default="merged_dels-recommended-multi_sample.csv")
parser.add_argument("--samples", default="samples.txt")
args=parser.parse_args()

AF=0.5
GENOTYPE="(0,1)"
QUAL=120.0

def main():
    vcf = VCF(args.input)
    samples=[]
    with open(args.samples, 'r') as f:
        for line in f.readlines():
            samples.append(line.strip())
    genotypes = [GENOTYPE for _ in samples]
    n_samples = len(samples)
    with open(args.output, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "id", "chr", "start", "stop", "svlen", "ref", "alt",
            "qual", "filter", "af", "info", *samples, "num_samples"
        ])
        for v in vcf:
            end = v.INFO.get('END')
            svlen = v.INFO.get('SVLEN')
            writer.writerow([
                v.ID,
                v.CHROM,
                v.start,
                v.end,
                svlen,
                v.REF,
                "<DEL>",
                QUAL,
                '[\'PASS\']',
                AF,
                dict(v.INFO),
                *genotypes,
                n_samples
            ])

if __name__=="__main__":
    main()
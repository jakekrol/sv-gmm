#!/usr/bin/env python3
import argparse
from cyvcf2 import VCF
from cyvcf2 import Writer
import glob
import os
import pandas as pd
import pysam
parser=argparse.ArgumentParser()
parser.add_argument('--indir',default='../../data/2025_12_3-pcawg_sv_callset/icgc_sv_public_passonly/icgc/open')
parser.add_argument("--outdir",default="sample_vcfs")
parser.add_argument("--infile_suffix",default="somatic.sv.bedpe.gz")
parser.add_argument("--fasta_header", default="fasta_header.txt")
parser.add_argument("--vcf2donor", default="../2026_11-icgc_merged_vcf/vcf2donor.tsv")
parser.add_argument("--icgc_metadata_sub", default="../../data/2026_11-icgc_metadata/pcawg-ega-metadata-map.tsv.gz")
args = parser.parse_args()

SVTYPE='DEL'

def tbl2vcf(df: pd.DataFrame, out: str, fasta_header: str, file_id: str):

    # sort
    chrom_order = {str(i):i for i in range(1,23)}
    chrom_order.update({"X":23, "Y":24})

    df = df.copy()
    df["_chrom_order"] = df["chrom1"].astype(str).map(chrom_order)
    df = df.sort_values(["_chrom_order", "start1"])

    # header
    header = pysam.VariantHeader()
    header.add_meta("fileformat", value="VCFv4.2")

    info_fields = [
        ("END", "1", "Integer", "End position"),
        ("SVTYPE", "1", "String", "Structural variant type"),
        ("SVLEN", "1", "Integer", "Structural variant length"),
        ("PE_SUPPORT", "1", "Integer", "Number of paired-end supporting reads"),
        ("SV_METHOD", "1", "String", "Structural variant calling methods")
    ]

    for id,number,t,description in info_fields:
        header.add_meta("INFO", items=[
            ("ID",id),
            ("Number",number),
            ("Type",t),
            ("Description",description)
        ])

    # contigs
    with open(fasta_header, 'r') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            contig = line.split()[0].replace('>', '')
            length = int(line.split(':')[-2])
            header.contigs.add(contig, length=length)

    # records
    df.reset_index(drop=True,inplace=True)
    with pysam.VariantFile(out, "wz", header=header) as vcf:
        for i,row in df.iterrows():
            start = int(row.start1)
            end = int(row.end2)
            record = vcf.new_record(
                contig=str(row.chrom1),
                start=start,
                stop=end,
                id=f"{file_id}_{i}",
                alleles=("N", "<DEL>")
            )
            record.stop = end
            record.info["SVTYPE"] = "DEL"
            record.info["SVLEN"] = abs(end-start)
            record.info["PE_SUPPORT"] = int(row.pe_support)
            record.info["SV_METHOD"] = str(row.svmethod)
            vcf.write(record)

def main():
    os.makedirs(args.outdir,exist_ok=True)
    df_vcf2donor = pd.read_csv(args.vcf2donor,sep="\t")
    df_vcf2donor['key'] = df_vcf2donor['vcf_file'].apply(lambda x: x.split('.')[0])
    df_vcf2donor.set_index('key',inplace=True)
    df_icgc_meta=pd.read_csv(args.icgc_metadata_sub,sep="\t")
    files = glob.glob(f"{args.indir}/*{args.infile_suffix}")
    assert len(files) > 0
    idx_sv=0
    for f in files:
        key = os.path.basename(f).split('.')[0]
        donor_id = df_vcf2donor.loc[key, 'ICGC_Donor']
        df = pd.read_csv(f,sep="\t")
        mask = (df['svclass'] == SVTYPE) & (df['chrom1'] == df['chrom2'])
        df = df[mask]
        df.reset_index(drop=True,inplace=True)
        if df.shape[0] < 1:
            continue
        # find PCAWG tumor file id
        mask = df_icgc_meta['ICGC_Donor'] == donor_id
        df_sub = df_icgc_meta[mask]
        file_id_status = 0
        for i,row in df_sub.iterrows():
            file_id = row['File_ID']
            specimen = row['Specimen_Type']
            data_type = row['Data_Type']
            seq = row['Experimental_Strategy']
            if (file_id != '.') and (specimen == 'tumor') and (data_type == 'BAM') and (seq == 'WGS'):
                file_id_status=1
                break
        if file_id_status != 1:
            continue
        outfile=os.path.join(
            args.outdir,
            file_id + '.vcf.gz'
        )
        if os.path.exists(outfile):
            continue
        tbl2vcf(df,outfile,args.fasta_header, file_id)
        # try:
        #     pysam.tabix_index(outfile, preset="vcf")
        # except OSError as e:
        #     print(e)
        #     breakpoint()

if __name__=="__main__":
    main()

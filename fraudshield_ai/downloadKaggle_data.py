
import kagglehub
import shutil
from pathlib import Path

# Base destination directory outside the Git repository
base_destination = (
    Path(__file__).resolve().parents[2] / "datasets"
)

# Create base directory
base_destination.mkdir(parents=True, exist_ok=True)

# All Kaggle datasets
datasets = {

    "PaySim":
        "ealaxi/paysim1",

    "AMLworld-Compact":
        "natnitarach/amlworld-compact",

    "IBM-AMLworld":
        "ealtman2019/ibm-transactions-for-anti-money-laundering-aml",

    "SAML-D":
        "berkanoztas/synthetic-transaction-monitoring-dataset-aml",

    "AMLSim":
        "anshankul/ibm-amlsim-example-dataset"

}

download_summary = {}

# Download all datasets
for folder_name, dataset_name in datasets.items():

    print("\n" + "=" * 80)
    print(f"Downloading dataset: {folder_name}")
    print(f"Kaggle source: {dataset_name}")
    print("=" * 80)

    destination = base_destination / folder_name

    try:

        # Download dataset from Kaggle
        download_path = kagglehub.dataset_download(
            dataset_name
        )

        # Create destination directory
        destination.mkdir(
            parents=True,
            exist_ok=True
        )

        # Copy all downloaded files
        shutil.copytree(
            download_path,
            destination,
            dirs_exist_ok=True
        )

        print("\nDataset downloaded successfully!")
        print("Dataset location:", destination)

        print("\nDownloaded files:")
        print("-" * 80)

        total_size = 0
        file_count = 0

        # Display all files and sizes
        for file in sorted(destination.rglob("*")):

            if file.is_file():

                size_mb = file.stat().st_size / (1024 * 1024)

                total_size += size_mb
                file_count += 1

                print(
                    f"{str(file.relative_to(destination)):<60}"
                    f"{size_mb:>12.2f} MB"
                )

        print("-" * 80)
        print(f"Total files : {file_count}")
        print(f"Total size  : {total_size:.2f} MB")
        print(f"Total size  : {total_size / 1024:.2f} GB")
        print("Status      : SUCCESS")

        download_summary[folder_name] = {
            "status": "SUCCESS",
            "files": file_count,
            "size_mb": total_size
        }

    except Exception as e:

        print(f"\nFailed to download: {folder_name}")
        print(f"Error: {e}")

        download_summary[folder_name] = {
            "status": "FAILED",
            "files": 0,
            "size_mb": 0
        }

# Final download summary
print("\n" + "=" * 80)
print("FRAUDSHIELD AI - DATASET DOWNLOAD SUMMARY")
print("=" * 80)

print(
    f"{'Dataset':<25}"
    f"{'Status':<15}"
    f"{'Files':>10}"
    f"{'Size (MB)':>15}"
)

print("-" * 80)

for name, details in download_summary.items():

    print(
        f"{name:<25}"
        f"{details['status']:<15}"
        f"{details['files']:>10}"
        f"{details['size_mb']:>15.2f}"
    )

print("-" * 80)

total_files = sum(
    item["files"]
    for item in download_summary.values()
)

total_size_mb = sum(
    item["size_mb"]
    for item in download_summary.values()
)

successful = sum(
    item["status"] == "SUCCESS"
    for item in download_summary.values()
)

print(f"Datasets requested  : {len(datasets)}")
print(f"Datasets successful : {successful}")
print(f"Datasets failed     : {len(datasets) - successful}")
print(f"Total files         : {total_files}")
print(f"Total size          : {total_size_mb:.2f} MB")
print(f"Total size          : {total_size_mb / 1024:.2f} GB")

print("\nBase dataset directory:")
print(base_destination)

print("=" * 80)
print("All download attempts completed.")
print("=" * 80)

import os
import django
import csv
from datetime import datetime

# Set up the Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ocean_analytics.settings')
django.setup()

# Now we can import your Django model
from analytics.models import SpeciesOccurrence

def run():
    """
    Reads data from the CSV file and loads it into the database.
    This version handles non-numeric quantities AND filters out "NA" scientific names.
    """
    csv_file_path = 'cleaned_obis_species_occurrences_with_quantity.csv'

    print(f"Opening CSV file: {csv_file_path}...")
    
    # --- IMPORTANT ---
    # Deleting old data to ensure a clean import.
    print("Deleting old data...")
    SpeciesOccurrence.objects.all().delete()
    print("Old data deleted.")

    print("Starting data import...")
    with open(csv_file_path, 'r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        
        for i, row in enumerate(reader):
            
            # Handle organism quantity, which might not be a valid number
            organism_quantity_value = None
            raw_quantity = row.get('organismQuantity')
            if raw_quantity:
                try:
                    organism_quantity_value = int(float(raw_quantity))
                except (ValueError, TypeError):
                    pass # Ignore non-numeric values like "present"

            # --- THE FIX FOR "NA" NAMES IS HERE ---
            # Handle scientific name, which might be "NA"
            scientific_name_value = row.get('scientificName')
            if scientific_name_value and scientific_name_value.strip().upper() == 'NA':
                scientific_name_value = None # Save as empty instead of "NA"

            # Create a dictionary to hold the model field data
            model_data = {
                'scientific_name': scientific_name_value, # Use the cleaned name
                'decimal_latitude': float(row['decimalLatitude']) if row.get('decimalLatitude') else None,
                'decimal_longitude': float(row['decimalLongitude']) if row.get('decimalLongitude') else None,
                'locality': row.get('locality'),
                'country': row.get('country'),
                'basis_of_record': row.get('basisOfRecord'),
                'organism_quantity': organism_quantity_value,
                'organism_quantity_type': row.get('organismQuantityType'),
            }

            # Handle the date field
            event_date_str = row.get('eventDate')
            if event_date_str:
                try:
                    model_data['event_date'] = datetime.fromisoformat(event_date_str.replace('Z', '+00:00'))
                except ValueError:
                    try:
                        model_data['event_date'] = datetime.strptime(event_date_str, '%Y-%m-%d')
                    except ValueError:
                        model_data['event_date'] = None
            else:
                model_data['event_date'] = None

            # Create and save the new database record, but only if there is a scientific name
            if model_data['scientific_name']:
                species_occurrence = SpeciesOccurrence(**model_data)
                species_occurrence.save()

            if (i + 1) % 1000 == 0:
                print(f"Processed {i + 1} records...")

    print("-----------------------------------")
    print("Data loading process complete!")
    print(f"Successfully loaded {SpeciesOccurrence.objects.count()} records into the database.")
    print("-----------------------------------")


# Run the function
if __name__ == '__main__':
    run()


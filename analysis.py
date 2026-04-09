import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

# ==========================================
# 1. DATA LOADING & WRANGLING (PART 2 REQ)
# ==========================================
print("Loading raw datasets...")
df_final = pd.read_csv("grand_final_results.csv")
df_meta = pd.read_csv("song_metadata.csv") # Reading the RAW file from Part 1

# --- Transformation: Clean and Map Host Countries ---
print("Wrangling metadata...")
host_mapping = {
    2016: 'Sweden', 2017: 'Ukraine', 2018: 'Portugal', 2019: 'Israel',
    2021: 'Netherlands', 2022: 'Italy', 2023: 'United Kingdom', 
    2024: 'Sweden', 2025: 'Switzerland'
}

df_meta['Host_Country'] = df_meta['Year'].map(host_mapping)

# Drop the messy HTML column if it exists
if 'Host_Location' in df_meta.columns:
    df_meta = df_meta.drop(columns=['Host_Location'])

# Save the cleaned version so you have proof of data treatment for your professors
df_meta.to_csv("cleaned_song_metadata.csv", index=False)
print("Saved clean metadata to 'cleaned_song_metadata.csv'")

# Clean numeric columns in the final results
df_final['Total_Points'] = pd.to_numeric(df_final['Total_Points'], errors='coerce').fillna(0)
df_final['Running_Order'] = pd.to_numeric(df_final['Running_Order'], errors='coerce')
df_final['Rank'] = pd.to_numeric(df_final['Rank'], errors='coerce')

# Merge results with our newly cleaned metadata
df_merged = pd.merge(df_final, df_meta, on='Year', how='left')

# Create a boolean column to flag if the country was the host that year
df_merged['Is_Host'] = (df_merged['Country'] == df_merged['Host_Country']).astype(int)

# ==========================================
# 2. VISUALIZATIONS & ANALYSIS
# ==========================================
sns.set_theme(style="whitegrid")

# ---------------------------------------------------------
# QUESTION 1: Does the "Death Slot" (Performing 2nd) ruin chances?
# ---------------------------------------------------------
print("Generating Question 1: Death Slot Plot...")
df_running = df_merged.dropna(subset=['Running_Order', 'Total_Points'])

slot_avg = df_running.groupby('Running_Order')['Total_Points'].mean().reset_index()

plt.figure(figsize=(10, 6))

colors = ['red' if slot == 2 else '#3B6FC5' for slot in slot_avg['Running_Order']]
plt.scatter(slot_avg['Running_Order'], slot_avg['Total_Points'], color=colors, s=100, zorder=5)

z = np.polyfit(slot_avg['Running_Order'], slot_avg['Total_Points'], 1)
p = np.poly1d(z)
plt.plot(slot_avg['Running_Order'], p(slot_avg['Running_Order']), "k--", alpha=0.6, label="Trendline")

plt.title('Question 1: The "Death Slot" - Average Points by Running Order')
plt.xlabel('Running Order Position')
plt.ylabel('Average Final Score (Total Points)')
plt.xticks(np.arange(1, 27, 1))

plt.scatter([], [], color='red', s=100, label='Position #2 (Death Slot)')
plt.legend()
plt.tight_layout()
plt.savefig('q1_death_slot.png', dpi=300)
plt.close()

# ---------------------------------------------------------
# QUESTION 2: The "Big Five" Curse
# ---------------------------------------------------------
print("Generating Question 2: The Big Five Curse Plot...")
big_five = ['France', 'Germany', 'Italy', 'Spain', 'United Kingdom']

# Feature Engineering: Flag if a country is in the Big 5
df_merged['Is_Big_Five'] = df_merged['Country'].apply(lambda x: 'Big 5 (Auto-Qualifiers)' if x in big_five else 'Regular Qualifiers')

plt.figure(figsize=(10, 6))

# Use seaborn boxplot to show the distribution of ranks
sns.boxplot(x='Is_Big_Five', y='Rank', hue='Is_Big_Five', data=df_merged, palette="Set2", legend=False)

plt.title('Question 2: The "Big Five" Curse - Final Rank Distribution')
plt.xlabel('Qualification Status')
plt.ylabel('Final Rank (1 = 1st Place)')
plt.gca().invert_yaxis() # Invert so 1st place is at the top!

plt.tight_layout()
plt.savefig('q2_big_five_curse.png', dpi=300)
plt.close()

# ---------------------------------------------------------
# QUESTION 3: Does the "Host Country Bump" truly exist?
# ---------------------------------------------------------
print("Generating Question 3: Host Country Bump Plot...")

host_countries = df_merged[df_merged['Is_Host'] == 1]['Country'].unique()
bump_data = []

for country in host_countries:
    host_rank = df_merged[(df_merged['Country'] == country) & (df_merged['Is_Host'] == 1)]['Rank'].mean()
    non_host_rank = df_merged[(df_merged['Country'] == country) & (df_merged['Is_Host'] == 0)]['Rank'].mean()
    
    if pd.notna(host_rank) and pd.notna(non_host_rank):
        bump_data.append({
            'Country': country,
            'Host_Rank': host_rank,
            'Non_Host_Rank': non_host_rank
        })

if len(bump_data) > 0:
    df_bump = pd.DataFrame(bump_data)

    x = np.arange(len(df_bump['Country']))
    width = 0.35

    plt.figure(figsize=(10, 6))
    plt.bar(x - width/2, df_bump['Non_Host_Rank'], width, label='Avg Rank (Non-Hosting Years)', color='gray')
    plt.bar(x + width/2, df_bump['Host_Rank'], width, label='Rank (Hosting Year)', color='gold')

    plt.title('Question 3: The Host Country "Curse" vs "Bump"')
    plt.ylabel('Final Rank (1 = 1st Place)')
    plt.xticks(x, df_bump['Country'])
    plt.legend()
    plt.gca().invert_yaxis() 
    plt.tight_layout()
    plt.savefig('q3_host_bump.png', dpi=300)
    plt.close()


# ---------------------------------------------------------
# QUESTION 4: Is there a Jury vs. Televote Bias?
# ---------------------------------------------------------
print("Generating Question 4: Jury vs. Televote Bias...")

# Clean columns that were stored as strings
df_merged['Televote_Points'] = pd.to_numeric(df_merged['Televote_Points'], errors='coerce').fillna(0)
df_merged['Jury_Points'] = pd.to_numeric(df_merged['Jury_Points'], errors='coerce').fillna(0)

# Calculate Point Differential
df_merged['Diff'] = df_merged['Jury_Points'] - df_merged['Televote_Points']

# Group by country to see the biggest historical outliers
bias = df_merged.groupby('Country')['Diff'].mean().sort_values().reset_index()
top_bias = pd.concat([bias.head(5), bias.tail(5)]) # Top 5 Jury darlings, Top 5 Public favorites

plt.figure(figsize=(10, 6))
sns.barplot(data=top_bias, x='Diff', y='Country', palette='coolwarm')
plt.title('Question 4: Jury Darlings vs. Public Favorites')
plt.xlabel('Avg Point Difference (Jury - Televote)')
plt.tight_layout()
plt.savefig('q4_jury_televote.png', dpi=300)
plt.close()

print("Success! Phase 2 analysis is complete.")
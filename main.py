#!/usr/bin/env python3
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as colors
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from cartopy.mpl.gridliner import LONGITUDE_FORMATTER, LATITUDE_FORMATTER
from matplotlib.cm import ScalarMappable
from matplotlib.gridspec import GridSpec
import xarray as xr

# Configuration flag for plotting bathymetry
PLOT_BATHYMETRY = False  # Set to False to disable bathymetry plotting

# Load data from files
data = np.loadtxt("latitud_longitud_grosor.txt")
lat = data[:, 0]  # First column is latitude
lon = data[:, 1]  # Second column is longitude
thickness = data[:, 2]  # Third column is thickness

# Load offshore data
offshore_data = np.loadtxt("offshore")
offshore_lat = offshore_data[:, 0]  # First column is latitude
offshore_thickness = offshore_data[:, 1]  # Second column is thickness

# Load latitude, thickness, standard deviation data
# Handle NaN values in the file
lat_thickness_std = np.genfromtxt("Latitude_grosor_devStandar.txt")
lat_std = lat_thickness_std[:, 0]  # First column is latitude
thickness_std = lat_thickness_std[:, 1]  # Second column is thickness
std_dev = lat_thickness_std[:, 2]  # Third column is standard deviation

# Print min/max values to verify data range
print(f"Latitude range: {lat.min()} to {lat.max()}")
print(f"Longitude range: {lon.min()} to {lon.max()}")
print(f"Thickness range: {thickness.min()} to {thickness.max()}")

# Create a new figure with a specific size and grid layout
fig = plt.figure(figsize=(20, 15))
# Use subplots_adjust to ensure proper alignment
plt.subplots_adjust(top=0.9)
# Create a more precise grid layout to ensure alignment
# Use equal width_ratios to make both plots the same width
gs = GridSpec(1, 2, width_ratios=[1, 1], figure=fig, wspace=0.0)  # Reduced wspace to 0

# Create a map using Cartopy with Mercator projection (left subplot)
ax1 = fig.add_subplot(gs[0], projection=ccrs.Mercator())

# Set the map extent (longitude/latitude bounds)
# Note: We're using negative values for longitude since it's west
# Adjust the latitude range to match the right plot (-47 to -10)
ax1.set_extent([-86, -62, -47, -10], crs=ccrs.PlateCarree())

# Load bathymetry data and plot it if enabled
topo_plot = None
if PLOT_BATHYMETRY:
    # Load topography data from netCDF file
    topo_data = xr.open_dataset("Chile-Peru_topo.grd")
    # Print the structure of the netCDF file to see available variables
    print("Topography data structure:")
    print(topo_data)

    # Get the variable names from the dataset
    var_names = list(topo_data.variables)
    print("Variable names:", var_names)

    # Extract the variables based on the actual structure
    # Typically, netCDF files for topography have x/y or lon/lat coordinates and a z variable for elevation
    # We'll try to identify these based on the variable names and dimensions
    if 'x' in var_names and 'y' in var_names:
        lons = topo_data.x.values
        lats = topo_data.y.values
        
        # Convert longitude from 0-360° to -180 to 180° if needed
        if np.any(lons > 180):
            print("Converting longitudes from 0-360° to -180 to 180° system")
            lons = np.where(lons > 180, lons - 360, lons)
            print(f"Longitude range after conversion: {lons.min()} to {lons.max()}")
            
    elif 'lon' in var_names and 'lat' in var_names:
        lons = topo_data.lon.values
        lats = topo_data.lat.values
        
        # Convert longitude from 0-360° to -180 to 180° if needed
        if np.any(lons > 180):
            print("Converting longitudes from 0-360° to -180 to 180° system")
            lons = np.where(lons > 180, lons - 360, lons)
            print(f"Longitude range after conversion: {lons.min()} to {lons.max()}")
            
    else:
        # If standard names aren't found, use the first two coordinates
        coord_names = list(topo_data.coords)
        if len(coord_names) >= 2:
            lons = topo_data[coord_names[0]].values
            lats = topo_data[coord_names[1]].values
            
            # Convert longitude from 0-360° to -180 to 180° if needed
            if np.any(lons > 180):
                print("Converting longitudes from 0-360° to -180 to 180° system")
                lons = np.where(lons > 180, lons - 360, lons)
                print(f"Longitude range after conversion: {lons.min()} to {lons.max()}")
                
        else:
            raise ValueError("Could not identify longitude and latitude coordinates in the netCDF file")

    # Find the data variable (usually 'z', 'elevation', 'topo', etc.)
    data_var = None
    for var in var_names:
        if var not in list(topo_data.coords):  # Skip coordinate variables
            data_var = var
            break

    if data_var is None:
        raise ValueError("Could not identify data variable in the netCDF file")

    topo = topo_data[data_var].values
    print(f"Using '{data_var}' as the topography data variable")

    # Create a mesh grid for plotting
    lon_grid, lat_grid = np.meshgrid(lons, lats)

    # Plot topography as a filled contour
    topo_levels = np.linspace(-8000, 6000, 20)  # Adjust range based on your data
    topo_cmap = plt.cm.terrain  # Use terrain colormap for topography
    topo_plot = ax1.contourf(
        lon_grid, lat_grid, topo, 
        levels=topo_levels, 
        cmap=topo_cmap, 
        transform=ccrs.PlateCarree(),
        alpha=0.7  # Slightly transparent to see other features
    )

# Add coastlines, borders, and other features
ax1.add_feature(cfeature.COASTLINE, linewidth=0.5)
ax1.add_feature(cfeature.BORDERS, linewidth=0.3)

# Add gridlines with specific latitude ticks to match the right plot
gl = ax1.gridlines(draw_labels=True, linewidth=0.5, color='gray', alpha=0.5, linestyle='--')
gl.top_labels = False
gl.right_labels = False
gl.ylocator = plt.FixedLocator([-47, -45, -40, -35, -30, -25, -20, -15, -10])
# Add x-locator to display longitude labels every 4 degrees
gl.xlocator = plt.FixedLocator([-84, -80, -76, -72, -68, -64, -62])

# Create a colormap for the thickness values
cmap = plt.cm.Spectral_r
norm = colors.Normalize(vmin=thickness.min(), vmax=thickness.max())

# Plot the data points with colors representing thickness
scatter = ax1.scatter(
    lon, 
    lat, 
    s=60,  # Reduced size for smaller points
    c=thickness,
    cmap=cmap,
    norm=norm,
    edgecolor='black',
    linewidth=0.3,  # Thinner outline for smaller points
    alpha=1.0,  # Fully opaque
    transform=ccrs.PlateCarree()
)

# Add a colorbar for the topography if bathymetry was plotted
if PLOT_BATHYMETRY and topo_plot is not None:
    topo_cax = fig.add_axes([0.54, 0.2, 0.01, 0.6])  # [left, bottom, width, height] - right side of map
    topo_cbar = plt.colorbar(topo_plot, cax=topo_cax)
    topo_cbar.set_label('Elevation (m)', rotation=90, labelpad=15)

# Add a colorbar for the thickness on the left side
# Use a separate axes for the colorbar to avoid affecting the main plot's dimensions
cax = fig.add_axes([0.07, 0.3, 0.01, 0.4])  # [left, bottom, width, height] - made smaller
cbar = plt.colorbar(scatter, cax=cax)
cbar.set_label('Thickness (m)', rotation=90, labelpad=10, fontsize=10)

# Add a title
ax1.set_title('Thickness Map of Chile', fontsize=16, fontweight='bold', pad=20)

# Add a scale bar (100 km)
# Calculate the position for the scale bar (bottom left corner with some padding)
scale_bar_x = -84  # Longitude position (moved to bottom left corner)
scale_bar_y = -45  # Latitude position (moved to bottom left corner)
scale_bar_length = 100  # Length in km

# Convert km to degrees (approximate at this latitude)
# At the equator, 1 degree is approximately 111 km
# We adjust for the latitude using the cosine of the latitude in radians
lat_factor = np.cos(np.radians(scale_bar_y))
scale_bar_length_degrees = scale_bar_length / (111 * lat_factor)

# Draw the scale bar
ax1.plot(
    [scale_bar_x, scale_bar_x + scale_bar_length_degrees], 
    [scale_bar_y, scale_bar_y], 
    'k-', 
    linewidth=1.5,  # Reduced linewidth
    transform=ccrs.PlateCarree()
)

# Add small vertical lines at the ends of the scale bar
tick_height = 0.15  # Reduced height of the ticks in degrees
ax1.plot(
    [scale_bar_x, scale_bar_x], 
    [scale_bar_y, scale_bar_y + tick_height], 
    'k-', 
    linewidth=1.5,  # Reduced linewidth
    transform=ccrs.PlateCarree()
)
ax1.plot(
    [scale_bar_x + scale_bar_length_degrees, scale_bar_x + scale_bar_length_degrees], 
    [scale_bar_y, scale_bar_y + tick_height], 
    'k-', 
    linewidth=1.5,  # Reduced linewidth
    transform=ccrs.PlateCarree()
)

# Add text label
ax1.text(
    scale_bar_x + scale_bar_length_degrees/2, 
    scale_bar_y + tick_height + 0.2, 
    '100 km', 
    horizontalalignment='center',
    verticalalignment='bottom',
    transform=ccrs.PlateCarree(),
    fontsize=9,  # Reduced font size
    fontweight='normal',  # Changed from bold to normal
    bbox=dict(facecolor='white', alpha=0.7, edgecolor='none', pad=1)
)

# Function to convert latitude to Mercator y-coordinate
def lat_to_mercator(lat):
    # Convert latitude to radians
    lat_rad = np.radians(lat)
    # Apply Mercator projection formula
    y = np.log(np.tan(np.pi/4 + lat_rad/2))
    return y

# Create the crustal thickness vs latitude plot (right subplot)
ax2 = fig.add_subplot(gs[1])

# Convert latitudes to Mercator projection
mercator_lat_std = lat_to_mercator(lat_std)
mercator_offshore_lat = lat_to_mercator(-offshore_lat)  # Negate to match the orientation

# Plot the data points with error bars from Latitude_grosor_devStandar.txt
# Filter out NaN values
valid_indices = ~np.isnan(thickness_std)
ax2.errorbar(
    thickness_std[valid_indices],
    mercator_lat_std[valid_indices],
    xerr=std_dev[valid_indices],
    fmt='o',
    color='blue',
    ecolor='blue',
    capsize=5,
    markersize=5,
    label='Thickness with std dev'
)

# Plot the offshore data points with red stars connected by a dashed line
ax2.scatter(
    offshore_thickness,
    mercator_offshore_lat,
    marker='*',
    color='red',
    s=100,
    label='Offshore data'
)
ax2.plot(
    offshore_thickness,
    mercator_offshore_lat,
    'r--',
    linewidth=1.5
)

# Set the axis labels and title
ax2.set_xlabel('Crustal thickness', fontsize=12)
ax2.set_ylabel('Latitude', fontsize=12)
ax2.set_title('Crustal Thickness vs Latitude', fontsize=16, fontweight='bold', pad=20)

# Set the y-axis limits to match the Mercator projection of the latitude range
ax2.set_ylim(lat_to_mercator(-47), lat_to_mercator(-10))

# Set the x-axis limits to match the image
ax2.set_xlim(5.5, 20.5)

# Add a grid
ax2.grid(True, linestyle='--', alpha=0.7)

# Remove the secondary x-axis at the top to avoid duplicate tick labels

# Set specific y-ticks for the right plot to match the left plot's latitude scale
lat_ticks = [-47, -45, -40, -35, -30, -25, -20, -15, -10]
mercator_ticks = [lat_to_mercator(lat) for lat in lat_ticks]
ax2.set_yticks(mercator_ticks)
ax2.set_yticklabels([f'{lat}' for lat in lat_ticks])

# Disable tight_layout as we'll manually adjust positions
# plt.tight_layout()

# Get the positions of both subplots
pos1 = ax1.get_position()
pos2 = ax2.get_position()

# Calculate the height and width for both plots
map_height = pos1.height

# Define fixed positions for both plots to ensure they have the same width
# and are properly aligned
left_plot_x = 0.15  # Left position of the left plot
plot_width = 0.38   # Width for both plots - increased slightly
gap = 0.01          # Gap between plots - reduced significantly

# Set positions for both plots
# Left plot (map)
new_pos1 = [left_plot_x, 0.1, plot_width, map_height]
ax1.set_position(new_pos1)

# Right plot (thickness vs latitude)
new_pos2 = [left_plot_x + plot_width + gap*0.1, 0.1, plot_width*0.5, map_height]
ax2.set_position(new_pos2)

# Save the figure as vector (PDF) and raster (PNG) formats
plt.savefig("chile_thickness_map.pdf", format='pdf', bbox_inches='tight')
plt.savefig("chile_thickness_map.png", dpi=300, bbox_inches='tight')

# Show the figure
plt.show()

print("Map created and saved as 'chile_thickness_map.pdf' (vector) and 'chile_thickness_map.png' (raster)")

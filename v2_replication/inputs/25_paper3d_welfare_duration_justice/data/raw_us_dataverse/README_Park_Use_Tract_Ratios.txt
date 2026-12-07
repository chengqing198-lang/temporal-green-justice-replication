================================================================================
Documentation: Urban Park Use in the United States at Census Tract 2017 - 2022.csv
================================================================================

Park Access for the ratio of people residing in each Census tract for the years 2017 - 2022
 at the weekly and seasonal average.
All census tracts are from the US Census Bureau’s Topologically Integrated GeographicEncoding 
and Reference (TIGER) system 2019. The 2019 tract files were used and align with the latest 
sociodemographic data available from the American Community Survey (ACS) as the denominator for each year. 

---------- FILE METADATA -------------------------------------------------------
File name:              Park_Use_Tract_Ratios_2017_2018.tab
File created by:        Kevin Lane (klane@bu.edu)
Date added:             08/18/24
Date last modified:     08/18/2024
Description:		Census tracts with seasonally calcualted park visit ratios from 2017-2018.

File name:              Park_Use_Tract_Ratios_2019_2021.tab
File created by:        Zach Popp (zpopp@bu.edu)
Date added:             08/18/2024
Date last modified:     08/18/2024
Description:		Census tracts with seasonally calcualted park visit ratios from 2019-2021.

File name:              Park_Use_Tract_Weekly_Ratios_2017.tab
File created by:        Zach Popp (zpopp@bu.edu)
Date added:             08/18/2024
Date last modified:     08/18/2024
Description:		Census tracts with weekly calcualted park visit ratios for 2017.

File name:              Park_Use_Tract_Weekly_Ratios_2018.tab
File created by:        Zach Popp (zpopp@bu.edu)
Date added:             08/18/2024
Date last modified:     08/18/2024
Description:		Census tracts with weekly calcualted park visit ratios for 2018.

File name:              Park_Use_Tract_Weekly_Ratios_2019.tab
File created by:        Zach Popp (zpopp@bu.edu)
Date added:             08/18/2024
Date last modified:     08/18/2024
Description:		Census tracts with weekly calcualted park visit ratios for 2019.

File name:              Park_Use_Tract_Weekly_Ratios_2020.tab
File created by:        Zach Popp (zpopp@bu.edu)
Date added:             08/18/2024
Date last modified:     08/18/2024
Description:		Census tracts with weekly calcualted park visit ratios for 2020.

File name:              Park_Use_Tract_Weekly_Ratios_2021.tab
File created by:        Zach Popp (zpopp@bu.edu)
Date added:             08/18/2024
Date last modified:     08/18/2024
Description:		Census tracts with weekly calcualted park visit ratios for 2021.

File name:              Park_Use_Tract_Weekly_Ratios_2022.tab
File created by:        Zach Popp (zpopp@bu.edu)
Date added:             08/18/2024
Date last modified:     08/18/2024
Description:		Census tracts with weekly calcualted park visit ratios for 2022.


---------- DATA EXTENT/RESOLUTION ----------------------------------------------

Time extent:            2017 - 2022
Time resolution:        Seasonal and weekly

Spatial extent:         498 US cities
Spatial resolution:     census tract

---------- CHANGES BY VERSION NUMBER -------------------------------------------
v01     No changes; this is the original dataset


---------- VARIABLES -----------------------------------------------------------
Tract_Fips  Census tract geographic identifier (2019)

Season	Season is classified into calendar months: winter (December, January, February), 
        spring (March, April, May), summer (June, July, August), and autumn (September, 
	October, November). 
Year	represents the year 2017 - 2021

Date	represents the middle of each week (Wednesday) in the weekly dataset

Visit_Mean	Is the seasonal average park usage ratio of census tract residents that visited a park
		calculated from the weekly data.	

Visit_SD	Is the seasonal standard deviation for the park usage ratio of census tract residents 
		that visited a park calculated from the weekly data.

Visit_Q1	Is the seasonal lower-bound quartile for the park usage ratio of census tract residents 
		that visited a park calculated from the weekly data.	

Visit_Median	Is the seasonal median for the park usage ratio of census tract residents 
		that visited a park calculated from the weekly data.

Visit_Q3	Is the seasonal upper-bound quartile for the park usage ratio of census tract residents 
		that visited a park calculated from the weekly data.





---------- RAW SOURCE DATA -----------------------------------------------------
Census Tract geospatial data source: 	https://www.census.gov/cgi-bin/geo/shapefiles/index.php
More info:      https://www.thelancet.com/pdfs/journals/lanplh/PIIS2542-5196(24)00125-6.pdf
		* Accessed 8 August. 2024


---------- DESCRIPTION OF DATA SET DERIVATION ----------------------------------
The process for developing the park usage data can be foudn in the manuscript
https://www.thelancet.com/pdfs/journals/lanplh/PIIS2542-5196(24)00125-6.pdf


---------- REFERENCES ----------------------------------------------------------
Young MT, Vispute S, Serghiou S, Kumok A, Shah Y, Lane KJ, Black-Ingersoll F, Brochu P, Bharel M, 
Skenazy S, Karthikesalingam A, Bavadekar S, Kansal M, Shekel T, Gabrilovich E, Wellenius GA. 
Quantifying urban park use in the USA at scale: empirical estimates of realised park usage using 
smartphone location data. Lancet Planet Health. 2024 Aug;8(8):e564-e573. 
doi: 10.1016/S2542-5196(24)00125-6. PMID: 39122325.
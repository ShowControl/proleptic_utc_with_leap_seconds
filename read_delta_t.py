#!/usr/bin/python3
# -*- coding: utf-8
#
# read_delta_t.py reads the file of Delta T values and other files
# to estimate delta T, then creates various useful files based on
# the data.
#
#   Copyright © 2026 by John Sauter <John_Sauter@systemeyescomputerstore.com>

#   This program is free software: you can redistribute it and/or modify
#   it under the terms of the GNU General Public License as published by
#   the Free Software Foundation, either version 3 of the License, or
#   (at your option) any later version.

#   This program is distributed in the hope that it will be useful,
#   but WITHOUT ANY WARRANTY; without even the implied warranty of
#   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#   GNU General Public License for more details.

#   You should have received a copy of the GNU General Public License
#   along with this program.  If not, see <http://www.gnu.org/licenses/>.

#   The author's contact information is as follows:
#     John Sauter
#     System Eyes Computer Store
#     20A Northwest Blvd.  Ste 345
#     Nashua, NH  03063-4066
#     telephone: (603) 424-1188
#     e-mail: John_Sauter@systemeyescomputerstore.com

import sys
import re
import hashlib
import datetime
import csv
from jdcal import gcal2jd, jd2gcal, is_leap
import numpy as np
from numpy.polynomial import Polynomial
import pandas as pd
from scipy import interpolate
import pprint
import argparse

parser = argparse.ArgumentParser (
  formatter_class=argparse.RawDescriptionHelpFormatter,
  description='Convert the file of Delta T values into '
  'a list of extraordinary days.',
  epilog='Copyright © 2026 by John Sauter' + '\n' +
  'License GPL3+: GNU GPL version 3 or later; ' + '\n' +
  'see <http://gnu.org/licenses/gpl.html> for the full text ' +
  'of the license.' + '\n' +
  'This is free software: you are free to change and redistribute it. ' + '\n' +
  'There is NO WARRANTY, to the extent permitted by law. ' + '\n' + '\n'
  'The input file has values for Delta T at various times; ' +
  'the output summarizes the information. ' + '\n')
parser.add_argument ('input1_file',
                     help='a Delta T file, in CSV format, with year fractions')
parser.add_argument ('output_file',
                     help='the resulting list of extraordinary days')
parser.add_argument ('--version', action='version', 
                     version='read_Delta_T 10.4 2026-11-17',
                     help='print the version number and exit')
parser.add_argument ('--trace', metavar='trace_file',
                     help='write trace output to the specified file')
parser.add_argument ('--USNO-delta-t', metavar='USNO_delta_t_input_file',
                     help='Read Delta T information from the USNO')
parser.add_argument ('--IERS-Bulletin-A',
                     metavar='IERS_Bulletin_A_input_file',
                     help='Read UT1-UTC projection formula from ' +
                     'IERS Bulletin A')
parser.add_argument ('--IERS-projection-days', type=int, default=0,
                     metavar='IERS_projection_days',
                     help='Number of days to project delta T using the IERS ' +
                     'formula in Bulletin A')
parser.add_argument ('--IERS-final', metavar='IERS_final_input_file',
                     help='Read Delta T information from the IERS')
parser.add_argument ('--IERS-leaps', action='store_true',
                     help='Use the IERS leap seconds starting in 1972')
parser.add_argument ('--Tony-Finch-leaps', action='store_true',
                     help='Use the Tony Finch leap seconds from 1958 ' +
                     'through 1971')
parser.add_argument ('--latex-output', metavar='latex_output_file',
                     help='write delta T data as a LaTeX longtable')
parser.add_argument ('--latex-start-jdn', metavar='latex_start_jdn',
                     help='earliest date to put in table')
parser.add_argument ('--latex-end-jdn', metavar='latex_end_jdn',
                     help='latest date to put in table')
parser.add_argument ('--csv-output', metavar='csv_output_file',
                     help='write delta T data as a CSV file')
parser.add_argument ('--csv-start-jdn', metavar='csv_start_jdn',
                     help='earliest date to put in CSV file')
parser.add_argument ('--csv-end-jdn', metavar='csv_end_jdn',
                     help='latest date to put in CSV file')
parser.add_argument ('--gnuplot-output', metavar='gnuplot_output_file',
                     help='write data for plotting by gnuplot')
parser.add_argument ('--gnuplot-start-jdn', metavar='gnuplot_start_jdn',
                     help='earliest date to put in the plot')
parser.add_argument ('--gnuplot-end-jdn', metavar='gnuplot_end_jdn',
                     help='latest date to put in the plot')
parser.add_argument ('--c-output', metavar='c_output_file',
                     help='write data for a C program')
parser.add_argument ('--c-start-jdn', metavar='c_start_jdn',
                     help='earliest date to put in the C file')
parser.add_argument ('--c-end-jdn', metavar='c_end_jdn',
                     help='latest date to put in the C file')
parser.add_argument ('--UT1UTC-output', metavar='UT1UTC_output_file',
                     help='write UT1-UTC values')
parser.add_argument ('--UT1UTC-start-jdn', metavar='UT1UTC_start_jdn',
                     help='earliest date to put in the UT1-UTC file')
parser.add_argument ('--UT1UTC-end-jdn', metavar='UT1UTC_end_jdn',
                     help='latest date to put in the UT1-UTC file')
parser.add_argument ('--max-abs-delta-t', type=int,
                     metavar='max_abs_delta_t',
                     help='Maximum value for the absolute value of delta T')
parser.add_argument ('--verbose', type=int, metavar='verbosity level',
                     help='control the amount of output from the program: ' +
                     '1 is normal, 0 suppresses summary messages')

do_trace = 0
tracefile = ""
do_USNO_delta_t_input = 0
USNO_delta_t_input_file = ""
do_IERS_projections = 0
IERS_Bulletin_A_input_file = ""
do_IERS_final_input = 0
IERS_final_input_is_csv = False
IERS_final_input_file = ""
do_IERS_leaps = 0
do_Tony_Finch_leaps = 0
do_latex_output = 0
latex_output_file = ""
latex_start_jdn = 0
latex_end_jdn = 0
have_latex_start_jdn = 0
have_latex_end_jdn = 0
do_csv_output = 0
csv_output_file = ""
csv_start_jdn = 0
csv_end_jdn = 0
have_csv_start_jdn = 0
have_csv_end_jdn = 0
do_gnuplot_output = 0
gnuplot_start_jdn = 0
gnuplot_end_jdn = 0
have_gnuplot_start_jdn = 0
have_gnuplot_end_jdn = 0
do_c_output = 0
c_start_jdn = 0
c_end_jdn = 0
have_c_start_jdn = 0
have_c_end_jdn = 0
do_UT1UTC_output = 0
UT1UTC_start_jdn = 0
UT1UTC_end_jdn = 0
have_UT1UTC_start_jdn = 0
have_UT1UTC_end_jdn = 0
have_max_abs_delta_t = False
verbosity_level = 1
error_counter = 0

# Subroutine to convert a Julian Day Number to its equivalent Gregorian date.
# format_no == 0: 01-Jan-2000
# format_no == 1: double the "-' on negative years for LaTeX
# format_no == 2: =date(2000,1,1) for a spreadsheet
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul",
               "Aug", "Sep", "Oct", "Nov", "Dec"] 
def greg (jdn, separator, format_no):
  ymdf = jd2gcal (float(jdn), 0.5)
  year_no = ymdf [0]
  month_no = ymdf [1]
  day_no = ymdf [2]
  month_name = month_names [month_no-1]
  if (format_no == 2):
    return ("=date(" + str(year_no) + "," + str(month_no) + "," +
            str(day_no) + ")")
  if ((format_no == 1) & (year_no < 0)):
    return  (str(day_no) + separator + month_name + separator +
            "-" + str(year_no))
  else:
    return (str(day_no) + separator + month_name + separator + str(year_no))

# Subroutine to convert a Gregorian year, month and day to its
# Julian Day Number.
def jdn (year_no, month_no, day_no):
  seq = gcal2jd (year_no, month_no, day_no)
  val = seq[0] + seq[1] - 0.5
  return (int(val))

# Subroutine to do the reverse:
def ymd_from_JDN (this_JDN):
  ymdf = jd2gcal (float(this_JDN), 0.5)
  year_no = ymdf [0]
  month_no = ymdf [1]
  mday_no = ymdf [2]
  return (year_no, month_no, mday_no)

# Parse the command line.
arguments = parser.parse_args ()
arguments = vars(arguments)

if (arguments ['trace'] != None):
  do_trace = 1
  trace_file_name = arguments ['trace']
  tracefile = open (trace_file_name, 'wt')

if (arguments ['USNO_delta_t'] != None):
  do_USNO_delta_t_input = 1
  USNO_delta_t_file_name = arguments ['USNO_delta_t']

if (arguments ['IERS_final'] != None):
  do_IERS_final_input = 1
  IERS_final_input_is_csv = True
  IERS_final_file_name = arguments ['IERS_final']

if (arguments ['IERS_Bulletin_A'] != None):
  do_IERS_projections = 1
  IERS_Bulletin_A_file_name = arguments ['IERS_Bulletin_A']

if (arguments ['IERS_projection_days'] != None):
    IERS_projection_days = arguments ['IERS_projection_days']
    
if (arguments ['IERS_leaps']):
  do_IERS_leaps = 1

if (arguments ['Tony_Finch_leaps']):
  do_Tony_Finch_leaps = 1

if (arguments ['latex_output'] != None):
  do_latex_output = 1
  latex_output_file_name = arguments ['latex_output']

if (arguments ['latex_start_jdn'] != None):
  have_latex_start_jdn = 1
  latex_start_jdn = int(arguments ['latex_start_jdn'])

if (arguments ['latex_end_jdn'] != None):
  have_latex_end_jdn = 1
  latex_end_date = int(arguments ['latex_end_jdn'])
    
if (arguments ['csv_output'] != None):
  do_csv_output = 1
  csv_output_file_name = arguments ['csv_output']

if (arguments ['csv_start_jdn'] != None):
  have_csv_start_jdn = 1
  csv_start_jdn = int(arguments ['csv_start_jdn'])

if (arguments ['csv_end_jdn'] != None):
  have_csv_end_jdn = 1
  csv_end_date = int(arguments ['csv_end_jdn'])
    
if (arguments ['gnuplot_output'] != None):
  do_gnuplot_output = 1
  gnuplot_output_file_name = arguments ['gnuplot_output']

if (arguments ['gnuplot_start_jdn'] != None):
  have_gnuplot_start_jdn = 1
  gnuplot_start_jdn = int(arguments ['gnuplot_start_jdn'])

if (arguments ['gnuplot_end_jdn'] != None):
  have_gnuplot_end_jdn = 1
  gnuplot_end_date = int(arguments ['gnuplot_end_jdn'])
    
if (arguments ['c_output'] != None):
  do_c_output = 1
  c_output_file_name = arguments ['c_output']

if (arguments ['c_start_jdn'] != None):
  have_c_start_jdn = 1
  c_start_jdn = int(arguments ['c_start_jdn'])

if (arguments ['c_end_jdn'] != None):
  have_c_end_jdn = 1
  c_end_date = int(arguments ['c_end_jdn'])
    
if (arguments ['UT1UTC_output'] != None):
  do_UT1UTC_output = 1
  UT1UTC_output_file_name = arguments ['UT1UTC_output']

if (arguments ['UT1UTC_start_jdn'] != None):
  have_UT1UTC_start_jdn = 1
  UT1UTC_start_jdn = int(arguments ['UT1UTC_start_jdn'])

if (arguments ['UT1UTC_end_jdn'] != None):
  have_UT1UTC_end_jdn = 1
  UT1UTC_end_date = int(arguments ['UT1UTC_end_jdn'])
    
if (arguments ['max_abs_delta_t'] != None):
  have_max_abs_delta_t = True
  max_abs_delta_t = int(arguments ['max_abs_delta_t'])

if (arguments ['verbose'] != None):
  verbosity_level = int(arguments ['verbose'])

# Create a function to interpolate the value of delta T.
delta_t = dict ()
# We will need to rebuild it when we change the data points we know.
def rebuild_interpolations():
  global deltaT
  delta_t_days = list(delta_t.keys())
  delta_t_values = list(delta_t.values())
  deltaT = interpolate.interp1d (delta_t_days, delta_t_values,
                               kind="slinear")
  return

# Record the source of delta T values.
delta_t_source = dict()

# Record all sources of delta T information.
# delta_t_all is a dictionary indexed source names.
# Each element is a dictionary indexed by Julian Day Number giving the
# value of delta T according to that source.
delta_t_all = dict()
source_list = list()

# Read the delta T data file into a dictionary.
# This first file is the delta T values for the past and future,
# based on old records of eclipses and lunar occulations.

file_name = arguments ['input1_file']
with open (file_name, 'rt') as csvfile:
    reader = csv.DictReader(csvfile)

    if (do_trace == 1):
      tracefile.write ("Reading " + file_name + ".\n")
    # Compute the limits of the data and store it in a list and a dictionary.
    min_year = -1.0
    max_year = -1.0
    for row in reader:
      # Convert year into Julian Day Numbers and populate our dictionary.
      year_float = float(row['year'])
      year_int = int (year_float)
      month_int = (int ((year_float - float(year_int)) * 12.0) + 1)
      if ('month' in row):
        month_int = int(row['month'])
      day_int = 1
      if ('day' in row):
        day_int = int(row['day'])
      this_JDN = jdn (year_int, month_int, day_int)
      this_MJD = this_JDN - 240000
      if ("MJD" in row):
        this_MJD = int(row["MJD"])
      this_delta_t = float(row['deltaT'])
      delta_t [this_JDN] = this_delta_t
      if (year_int <= 2020):
        source = "Eclipses and Lunar Occulations"
      else:
        source = "Astronomical Projection"
      delta_t_source[this_JDN] = source
      if (source not in delta_t_all):
        delta_t_all[source] = dict()
        source_list = source_list + [source]
      this_delta_t_source = delta_t_all[source]
      this_delta_t_source[this_JDN] = this_delta_t
      if (do_trace == 1):
        tracefile.write ("JDN " + str(this_JDN) + ": " +
                         "Year " + str(year_int) + " " +
                         "Month " + str(month_int) + " " +
                         "Day of month " + str(day_int) + " " +
                         "MJD " + str(this_MJD) + " " +
                         "deltaT " + str(delta_t[this_JDN]) + ".\n")
      # Track the limits of the date
      new_year = float(row['year'])
      if ((min_year == -1.0) | (min_year > new_year)):
        min_year = new_year
        start_date = this_JDN
      if ((max_year == -1.0) | (max_year < new_year)):
        max_year = new_year
        end_date = this_JDN

# Add some dates beyond January 1, 2500 based on wild speculation.
# These are projections from NASA made in 2005.
source_name = "Wild Speculation"
source_dict = dict()
delta_t_all[source_name] = source_dict
source_list = source_list + [source_name]
for the_year in range (2600, 7001):
  this_JDN = jdn (the_year, 1, 1)
  this_delta_T = (67.62 + (0.3645 * (the_year - 2015)) +
                  0.0039755 * ((the_year - 2015) ** 2))
  delta_t[this_JDN] = this_delta_T
  source_dict[this_JDN] = this_delta_T
  delta_t_source[this_JDN] = source_name
  if (do_trace == 1):
    tracefile.write ("JDN " + str(this_JDN) + ": Wild Speculation " +
                     "deltaT " + str(delta_t[this_JDN]) + ".\n")
  end_date = this_JDN
  max_year = 7000
        
# Adjust the values of delta_t so January 1, 1958, is 32.184.
DTAI_base_date = jdn(1958, 1, 1)
DTAI_base_dt = delta_t [DTAI_base_date]
for this_JDN in delta_t:
  old_delta_t = delta_t[this_JDN]
  delta_t[this_JDN] = old_delta_t + 32.184 - DTAI_base_dt

for source in source_list:
  this_delta_t_source = delta_t_all[source]
  for this_JDN in this_delta_t_source:
    old_delta_t = this_delta_t_source[this_JDN]
    this_delta_t_source[this_JDN] = old_delta_t + 32.184 - DTAI_base_dt
    
DTAI_base_dt = delta_t [DTAI_base_date]

rebuild_interpolations()

# Optionally, override the Delta T values from historical data
# with observed data from USNO.
if (do_USNO_delta_t_input):
  source = "USNO delta T records"
  if (do_trace == 1):
    tracefile.write ("Delta T values from USNO:\n")
  with open (USNO_delta_t_file_name, 'rt') as csvfile:
    reader = csv.DictReader(csvfile,delimiter=';')
    # Overwrite the data from the first file with the data from this
    # file, where they conflict.
    for row in reader:
      # Convert year into Julian Day Numbers and populate our dictionary.
      year_float = float(row['year'])
      year_int = int (year_float)
      month_int = int(row['month'])
      day_int = int(row['day'])
      this_JDN = jdn (year_int, month_int, day_int)
      new_delta_t = float(row['delta_T'])
      if (this_JDN in delta_t):
        old_delta_t = delta_t[this_JDN]
        difference = new_delta_t - old_delta_t
        if (do_trace == 1):
          tracefile.write (greg(this_JDN, " ", 0) + ": Delta T changes" +
                           " from " + str(old_delta_t) +
                           " by " + str(difference) +
                           " to " + str(new_delta_t) + ".\n")
      else:
        if (do_trace == 1):
          tracefile.write (greg(this_JDN, " ", 0) + ": Delta T " +
                           " set to " + str(new_delta_t) + ".\n")
      delta_t[this_JDN] = new_delta_t
      delta_t_source[this_JDN] = source
      if (source not in delta_t_all):
        delta_t_all[source] = dict()
        source_list = source_list + [source]
      this_delta_t_source = delta_t_all[source]
      this_delta_t_source[this_JDN] = new_delta_t

  rebuild_interpolations()

  #
  # Tell the trace file the resulting delta T and delta T source information.
  #
  if (do_trace == 1):
    tracefile.write ("After " + source + ":\n")
    tracefile.write ("delta_t:\n")
    pprint.pprint (delta_t, tracefile)
    tracefile.write ("delta_t_source:\n")
    pprint.pprint (delta_t_source, tracefile)
  
#
# The most accurate source of delta T information available is the
# daily UT1-UTC values kept by the IERS.  However, to convert
# UT1-UTC to delta T, we must know how many leap seconds have been
# counted up to the specified date.  Create a dictionary to hold
# that information.
#
leap_dates = dict ()
leap_count = 10

# Record a leap second.
def record_leap (year, month, day):
  global leap_count
  leap_count = leap_count + 1
  this_JDN = jdn (year, month, day)
  leap_dates[this_JDN] = leap_count
  return

# Compute the number of leap seconds before the specified day.
def leaps_since (this_JDN):
  test_jdn = this_JDN - 1
  while (test_jdn not in leap_dates):
    test_jdn = test_jdn - 1
  return leap_dates [test_jdn]

#
# The official leap seconds table from IERS,
# last updated July 7, 2016, to include December 31, 2016.
#
record_leap(1972,6,30)
record_leap(1972,12,31)
record_leap(1973,12,31)
record_leap(1974,12,31)
record_leap(1975,12,31)
record_leap(1976,12,31)
record_leap(1977,12,31)
record_leap(1978,12,31)
record_leap(1979,12,31)
record_leap(1981,6,30)
record_leap(1982,6,30)
record_leap(1983,6,30)
record_leap(1985,6,30)
record_leap(1987,12,31)
record_leap(1989,12,31)
record_leap(1990,12,31)
record_leap(1992,6,30)
record_leap(1993,6,30)
record_leap(1994,6,30)
record_leap(1995,12,31)
record_leap(1997,6,30)
record_leap(1998,12,31)
record_leap(2005,12,31)
record_leap(2008,12,31)
record_leap(2012,6,30)
record_leap(2015,6,30)
record_leap(2016,12,31)

#
# If requested, project values of Delta T based on a formula from
# the latest IERS Bulletin A.
#

def UT2_seasonal (target_JDN):
  target_MJD = target_JDN - 2400000
  # Target_T is the Besselian year.
  target_T = 2000.000 + ((float(target_MJD) - 51544.03) / 365.2422)
  return (0.022 * np.sin(2.0*np.pi*target_T)
          - 0.012 * np.cos(2.0*np.pi*target_T)
          - 0.006 * np.sin(4.0*np.pi*target_T)
          + 0.007 * np.cos(4.0*np.pi*target_T))

if (do_IERS_projections):
  
  if (do_trace == 1):
    tracefile.write ("Delta T based on the IERS projection for UT1-UTC:\n")

  # Project UT1-UTC and thus deltaT using formulas from the IERS Bulletin A.
  
  source = "IERS UT1-UTC projection"
  future_source = "Astronomical Projection"

  # Scan the text of IERS Bulletin A, downloaded from their web site, to
  # extract the formula for projecting UT1-UTC.
  
  line_number = 0
  with open (IERS_Bulletin_A_file_name, 'rt') as infile:
    text_line = infile.readline()
    while (text_line != ''):
      line_number = line_number + 1
      if (line_number == 8):
        left_side = text_line[0:40]
        left_side = left_side.rstrip()
        left_side = left_side.lstrip()
        datetime_object = datetime.datetime.strptime (left_side, '%d %B %Y')
        date_object = datetime_object.date()
        if (verbosity_level > 0):
          print ('IERS Bulletin A is dated ' +
                 date_object.strftime('%A %B %d, %Y') + ".")
        if (do_trace == 1):
          tracefile.write ("IERS Bulletin A is dated " +
                           date_object.strftime('%A %B %d, %Y') + ".\n")
      if (text_line[0:19] == '         UT1-UTC = '):
        UT2_offset = text_line[19:26]
        UT2_offset = float(UT2_offset)
        UT2_slope = text_line[27] + text_line[29:36]
        UT2_slope = float(UT2_slope)
        UT2_base_MJD = text_line[44:49]
        UT2_base_MJD = int(UT2_base_MJD)
      text_line = infile.readline()

  UT2_base_JDN = UT2_base_MJD + 2400000
  start_MJD = UT2_base_MJD
  projection_start_JDN = start_MJD + 2400000
  if (IERS_projection_days < 0):
    IERS_projection_days = jdn(7000,1,1) - projection_start_JDN
  if (IERS_projection_days == 0):
    IERS_projection_days = jdn(7000,1,1) - projection_start_JDN
  end_MJD = start_MJD + IERS_projection_days
  projection_end_JDN = end_MJD + 2400000
  if (verbosity_level > 0):
    print ("UT2_base_MJD = " + str(UT2_base_MJD) +
           ", UT2_slope = " + format(UT2_slope, ".5f") +
           ", UT2_offset = " + str(UT2_offset) + "\n" +
           "  projected for " + str(IERS_projection_days) + " days: " +
           " from " + greg (UT2_base_JDN, "-", 0) +  " to " +
           greg (projection_end_JDN, "-", 0) + ".")
        
  if (do_trace == 1):
    tracefile.write ("UT2_base_MJD = " + str(UT2_base_MJD) +
                     ", UT2_slope = " + str(UT2_slope) +
                     ", UT2_offset = " + str(UT2_offset) +
                     ", projected for " + str(IERS_projection_days) +
                     " days: from " + greg (UT2_base_JDN, "-", 0) +
                     " to " + greg (projection_end_JDN, "-", 0) +
                     ".\n")
  leap_offset = 0

  for target_JDN in range(projection_start_JDN, projection_end_JDN):
    target_MJD = target_JDN - 2400000
    
    # Estimate UT1-UTC (ignoring future leap seconds) using the formula
    # provided by the IERS.
    ut1_minus_utc = (UT2_offset + (UT2_slope * (target_MJD - UT2_base_MJD)) -
                     UT2_seasonal (target_JDN))
    
    # We must deduce Delta T from UT1-UTC, which requires
    # knowing how many leap seconds have passed.
    # The projection ignores future leap seconds, so we do too.
    leaps_since_JDN = leaps_since (UT2_base_JDN)
    new_delta_t = 32.184 - ut1_minus_utc + leaps_since_JDN
    if (do_trace == 1):
      tracefile.write (" ut1_minus_utc = " + str(ut1_minus_utc) +
                       " leaps since = " + str(leaps_since_JDN) + ".\n")
    if (target_JDN in delta_t):
      old_delta_t = delta_t[target_JDN]
      difference = new_delta_t - old_delta_t
      if (do_trace == 1):
        tracefile.write (greg(target_JDN, " ", 0) + ": Delta T changes" +
                         " from " + str(old_delta_t) +
                         " by " + str(difference) +
                         " to " + str(new_delta_t) + ".\n")
    else:
      if (do_trace == 1):
        tracefile.write (greg(target_JDN, " ", 0) + ": Delta T " +
                         " set to " + str(new_delta_t) + ".\n")
    delta_t [target_JDN] = new_delta_t
    delta_t_source[target_JDN] = source
    delta_t_source[target_JDN+1] = future_source
    delta_t[target_JDN] = new_delta_t
    delta_t_source[target_JDN] = source
    if (source not in delta_t_all):
      delta_t_all[source] = dict()
      source_list = source_list + [source]
    this_delta_t_source = delta_t_all[source]
    this_delta_t_source[target_JDN] = new_delta_t

  #
  # Tell the trace file the resulting delta T and delta T source information.
  #
  if (do_trace == 1):
    tracefile.write ("After " + source + ":\n")
    tracefile.write ("delta_t:\n")
    pprint.pprint (delta_t, tracefile)
    tracefile.write ("delta_t_source:\n")
    pprint.pprint (delta_t_source, tracefile)

#
# If requested, read the latest information about Earth orientation
# from the IERS, and extract Delta T information from it.
#
last_delta_T_from_IERS = 0
last_delta_T_from_IERS_date = 0

if (do_IERS_final_input):

  if (do_trace == 1):
    tracefile.write ("Delta T deduced from IERS values of UT1-UTC:\n")

  # Read the values of UT1-UTC provided by the IERS.  These are daily
  # values since 1973 up to the present, and predicted for the next
  # year.  The non-CSV version of the file is formatted as follows:
  
  # Col.#    Format  Quantity
  # -------  ------  ----------------------------------------------------------
  # 1-2      I2      low two digits of year (to get true calendar year,
  #                  add 1900 for MJD<=51543 or add 2000 for MJD>=51544)
  # 3-4      I2      month number
  # 5-6      I2      day of month
  # 7        X       [blank]
  # 8-15     F8.2    fractional Modified Julian Date (MJD UTC)
  # 16       X       [blank]
  # 17       A1      IERS (I) or Prediction (P) flag for Bull. A
  #                  polar motion values
  # 18       X       [blank]
  # 19-27    F9.6    Bull. A PM-x (sec. of arc)
  # 28-36    F9.6    error in PM-x (sec. of arc)
  # 37       X       [blank]
  # 38-46    F9.6    Bull. A PM-y (sec. of arc)
  # 47-55    F9.6    error in PM-y (sec. of arc)
  # 56-57    2X      [blanks]
  # 58       A1      IERS (I) or Prediction (P) flag for Bull. A UT1-UTC values
  # 59-68    F10.7   Bull. A UT1-UTC (sec. of time)
  # 69-78    F10.7   error in UT1-UTC (sec. of time)
  # 79       X       [blank]
  # 80-86    F7.4    Bull. A LOD (msec. of time) -- NOT ALWAYS FILLED
  # 87-93    F7.4    error in LOD (msec. of time) -- NOT ALWAYS FILLED
  # 94-95    2X      [blanks]
  # 96       A1      IERS (I) or Prediction (P) flag
  #                  for Bull. A nutation values
  # 97       X       [blank]
  # 98-106   F9.3    Bull. A dPSI (msec. of arc)
  # 107-115  F9.3    error in dPSI (msec. of arc)
  # 116      X       [blank]
  # 117-125  F9.3    Bull. A dEPSILON (msec. of arc)
  # 126-134  F9.3    error in dEPSILON (msec. of arc)
  # 135-144  F10.6   Bull. B PM-x (sec. of arc)
  # 145-154  F10.6   Bull. B PM-y (sec. of arc)
  # 155-165  F11.7   Bull. B UT1-UTC (sec. of time)
  # 166-175  F10.3   Bull. B dPSI (msec. of arc)
  # 176-185  F10.3   Bull. B dEPSILON (msec. of arc)

  if (IERS_final_input_is_csv):

    # We are able to use the finals.all.csv file instead
    # of the flat file.
    with open (IERS_final_file_name, 'r') as csvfile:
      reader = csv.reader(csvfile, delimiter=';')

      if (do_trace == 1):
        tracefile.write ("Reading " + IERS_final_file_name + ".\n")
      for row in reader:
        if (do_trace == 1):
          pprint.pprint (row, tracefile)
        this_MJD = row[0]
        if (this_MJD == "MJD"):
          continue
        
        this_MJD = int(this_MJD)
        ut1_minus_utc = row[14]
        if ((ut1_minus_utc == "") or (ut1_minus_utc.isspace())):
          continue
        ut1_minus_utc = float(ut1_minus_utc)
        
        type_UT1_UTC = row[13]
        
        this_year = int(row[1])
        this_JDN = this_MJD + 2400000

        if (do_trace == 1):
          tracefile.write ("JDN " + str(this_JDN) + ": " +
                           "MJD " + str(this_MJD) + " " +
                           "UT1-UTC " + str(ut1_minus_utc) + " " +
                           "type_UT1-UTC " + type_UT1_UTC + " " +
                           "Year " + str(this_year) +
                           ".\n")
        # We must deduce Delta T from UT1-UTC, which requires
        # knowing how many leap seconds have passed.
        leaps_since_jdn = leaps_since (this_JDN)
        new_delta_t = 32.184 - ut1_minus_utc + leaps_since_jdn
        source = "IERS UT1-UTC " + type_UT1_UTC
        last_delta_T_from_IERS = new_delta_t
        last_delta_T_from_IERS_date = this_JDN
        if (do_trace == 1):
          tracefile.write (" ut1_minus_utc = " + str(ut1_minus_utc) +
                           " leaps since = " + str(leaps_since_jdn) +
                           " source = " + source + ".\n")
        if (this_JDN in delta_t):
          old_delta_t = delta_t[this_JDN]
          difference = new_delta_t - old_delta_t
          if (do_trace == 1):
            tracefile.write (greg(this_JDN, " ", 0) + ": Delta T changes" +
                             " from " + str(old_delta_t) +
                             " by " + str(difference) +
                             " to " + str(new_delta_t) + ".\n")
        else:
          old_delta_t = deltaT(this_JDN)
          difference = new_delta_t - old_delta_t
          if (do_trace == 1):
            tracefile.write (greg(this_JDN, " ", 0) + ": Delta T changes" +
                             " from " + str(old_delta_t) +
                             " (interpolated)" +
                             " by " + str(difference) +
                             " to " + str(new_delta_t) + ".\n")
        delta_t [this_JDN] = new_delta_t
        delta_t_source[this_JDN] = source
        if (source not in delta_t_all):
          delta_t_all[source] = dict()
          source_list = source_list + [source]
      this_delta_t_source = delta_t_all[source]
      this_delta_t_source[this_JDN] = new_delta_t

      # Track the limits of the date
      if ((min_year == -1.0) | (min_year > this_year)):
        min_year = this_year
        start_date = this_JDN
      if ((max_year == -1.0) | (max_year < this_year)):
        max_year = this_year
        end_date = this_JDN
        
  else:
    # Reading the finals.all file in the flat (non-csv) format.

    with open (IERS_final_file_name) as fnf_file:
      for this_record in fnf_file:
        this_MJD = float(this_record[7:15])
        this_MJD = int(this_MJD);
        ut1_minus_utc = this_record[58:68]
        if (ut1_minus_utc.isspace()):
          continue;
        ut1_minus_utc = float(ut1_minus_utc)
        type_UT1_UTC = this_record[57:58]
        if (type_UT1_UTC == "I"):
          type_UT1_UTC = "final"
        else:
          if (type_UT1_UTC == "P"):
            type_UT1_UTC = "prediction"
        this_year = int(this_record[0:2])
        if (this_MJD <= 51543):
          this_year = this_year + 1900
        else:
          this_year = this_year + 2000
    
        this_JDN = this_MJD + 2400000
        if (do_trace == 1):
          tracefile.write ("JDN " + str(this_JDN) + ": " +
                           "MJD " + str(this_MJD) + " " +
                           "UT1-UTC " + str(ut1_minus_utc) + " " +
                           "type_UT1-UTC " + type_UT1_UTC + " " +
                           "Year " + str(this_year) +
                           ".\n")
        # We must deduce Delta T from UT1-UTC, which requires
        # knowing how many leap seconds have passed.
        leaps_since_jdn = leaps_since (this_JDN)
        new_delta_t = 32.184 - ut1_minus_utc + leaps_since_jdn
        source = "IERS UT1-UTC " + type_UT1_UTC
        last_delta_T_from_IERS = new_delta_t
        last_delta_T_from_IERS_date = this_JDN
        if (do_trace == 1):
          tracefile.write (" ut1_minus_utc = " + str(ut1_minus_utc) +
                           " leaps since = " + str(leaps_since_jdn) +
                           " source = " + source + ".\n")
        if (this_JDN in delta_t):
          old_delta_t = delta_t[this_JDN]
          difference = new_delta_t - old_delta_t
          if (do_trace == 1):
            tracefile.write (greg(this_JDN, " ", 0) + ": Delta T changes" +
                             " from " + str(old_delta_t) +
                             " by " + str(difference) +
                             " to " + str(new_delta_t) + ".\n")
        else:
          old_delta_t = deltaT(this_JDN)
          difference = new_delta_t - old_delta_t
          if (do_trace == 1):
            tracefile.write (greg(this_JDN, " ", 0) + ": Delta T changes" +
                             " from " + str(old_delta_t) +
                             " (interpolated)" +
                             " by " + str(difference) +
                             " to " + str(new_delta_t) + ".\n")
        delta_t [this_JDN] = new_delta_t
        delta_t_source[this_JDN] = source
        if (source not in delta_t_all):
          delta_t_all[source] = dict()
          source_list = source_list + [source]
        this_delta_t_source = delta_t_all[source]
        this_delta_t_source[this_JDN] = new_delta_t

        # Track the limits of the date
        if ((min_year == -1.0) | (min_year > this_year)):
          min_year = this_year
          start_date = this_JDN
          if ((max_year == -1.0) | (max_year < this_year)):
            max_year = this_year
            end_date = this_JDN

  rebuild_interpolations()
  #
  # Tell the trace file the resulting delta T and delta T source information.
  #
  if (do_trace == 1):
    tracefile.write ("After IERS UT1-UTC final and prediction:\n")
    tracefile.write ("delta_t:\n")
    pprint.pprint (delta_t, tracefile)
    tracefile.write ("delta_t_source:\n")
    pprint.pprint (delta_t_source, tracefile)

#
# Create a parabola based on the IERS delta T information and
# future predictions of delta T.
#
if (last_delta_T_from_IERS_date > 0):
  if (verbosity_level > 0):
    print ("last delta T from IERS date: " + str(last_delta_T_from_IERS_date) +
           ".5 = " + greg(last_delta_T_from_IERS_date, " ", 0) + ".")
    print ("last delta T from IERS value: " + str(last_delta_T_from_IERS) +
           ".")
    
  if (do_trace > 0):
    tracefile.write ("last delta T from IERS date: " +
                     str(last_delta_T_from_IERS_date) + " = " +
                     greg(last_delta_T_from_IERS_date, " ", 0) + ".\n")
    tracefile.write ("last delta T from IERS data: " +
                     str(last_delta_T_from_IERS) + ".\n")
  #
  # A parabola can be approximated from three or more known points.
  # Use the delta T values for the last date for which we have an estimate
  # from the IERS and some additional past and future values.

  x_vals = [
#    jdn(1700,1,1),
    jdn(1895,1,1),
#    last_delta_T_from_IERS_date,
#    projection_end_JDN,
    jdn(2030,1,1),
    jdn(2040,1,1),
    jdn(2050,1,1),
    jdn(2100,1,1),
#    jdn(2200,1,1),
#    jdn(2300,1,1),
#    jdn(2400,1,1),
    end_date
  ]
  weights = [
#    1.0,
    1.0,
#    1024.0,
#    512.0,
    256.0,
    128.0,
    64.0,
    32.0,
#    16.0,
#    8.0,
#    4.0,
    2.0
  ]

  # Rather than use the important points, use all the points since -2000
#  x_vals=list()
#  weights=list()
#  for jdn_val in range(start_date, end_date+1):
#    x_vals.append(jdn_val)
#    weights.append(1.0)

  # The Y value corresponding to each X value is the value of delta T
  # at that date.
    
  y_vals=list()
  for pos_index in range(len(x_vals)):
    y_vals.append(deltaT(x_vals[pos_index]))
    
  if (do_trace > 0):
    tracefile.write ("Parabola: dates, delta T and weights:\n")
    for pos_index in range(len(x_vals)):
      tracefile.write (" " + greg(x_vals[pos_index], "-", 0) +
                       " is " + str(y_vals[pos_index]) +
                       " weight " + str(weights[pos_index]) + "\n")


  # If we have only three points we can calculate the three parameters
  # of the parabola directly.
  def calc_parabola_vertex(x1, y1, x2, y2, x3, y3):
    '''
    Adapted and modifed to get the unknowns for defining a parabola:
    http://stackoverflow.com/questions/717762/
                   how-to-calculate-the-vertex-of-a-parabola-given-three-points
		'''

    denom = (x1-x2) * (x1-x3) * (x2-x3)
    A = (x3 * (y2-y1) + x2 * (y1-y3) + x1 * (y3-y2)) / denom
    B = (x3*x3 * (y1-y2) + x2*x2 * (y3-y1) + x1*x1 * (y2-y3)) / denom
    C = ((x2 * x3 * (x2-x3) * y1+x3 * x1 * (x3-x1) * y2+x1 * x2 * (x1-x2) * y3)
         / denom)
    return A,B,C
              
  # Calculate the unknowns of the equation y=ax^2+bx+c
  p = Polynomial.fit(x_vals, y_vals, 2)
  pnormal = p.convert(domain=(-1, 1))
  a = pnormal.coef[2]
  b = pnormal.coef[1]
  c = pnormal.coef[0]

  if (verbosity_level > 0):
    print ("Polynomial Parabola a,b,c = \n" +
           "  " + str(a) + ", " + str(b) + ", " + str(c) + ".")

  if (len(x_vals) == 3):
    (a,b,c) = calc_parabola_vertex (x_vals[0], y_vals[0],
                                    x_vals[1], y_vals[1],
                                    x_vals[2], y_vals[2])
    if (verbosity_level > 0):
      print ("Calculated Parabola a,b,c = " + str(a) + ", " +
             str(b) + ", " + str(c) + ".")
      
  if (do_trace > 0):
    tracefile.write ("Parabola a,b,c = " + str(a) + ", " +
                     str(b) + ", " +
                     str(c) + ".\n")

  # Subroutine to do a linear interpolation between two points
  # in the astronomical projection or the projection based on
  # eclipses and lunar occulations.  Add in the seasonal UT2 correction.
  def astro_interpolate (the_JDN):
    global delta_t_all
    astro_and_eclipses_delta_t_dict = dict()
    astro_delta_t_dict = delta_t_all["Astronomical Projection"]
    eclipses_delta_t_dict = delta_t_all["Eclipses and Lunar Occulations"]
    wild_speculation_delta_t_dict = delta_t_all["Wild Speculation"]
    astro_and_eclipses_delta_t_dict.update(eclipses_delta_t_dict)
    astro_and_eclipses_delta_t_dict.update(astro_delta_t_dict)
    astro_and_eclipses_delta_t_dict.update(wild_speculation_delta_t_dict)
    if (the_JDN in astro_and_eclipses_delta_t_dict):
      return astro_and_eclipses_delta_t_dict[the_JDN]
    # Fill in missing values using linear interpolation.
    if (do_trace > 0):
      tracefile.write ("Interpolating: ")
      tracefile.write ("the_JDN " + str(the_JDN) + ".5.\n")
    for probe_JDN in astro_and_eclipses_delta_t_dict:
      if (probe_JDN < the_JDN):
        prev_JDN = probe_JDN
      if (probe_JDN > the_JDN):
        next_JDN = probe_JDN
        break
    prev_delta_t = astro_and_eclipses_delta_t_dict [prev_JDN]
    next_delta_t = astro_and_eclipses_delta_t_dict [next_JDN]
    JDN_range = next_JDN - prev_JDN
    if (do_trace > 0):
      tracefile.write ("prev JDN: " + str(prev_JDN) + ".5 -> " +
                       str(prev_delta_t) + ".\n" +
                       "next JDN: " + str(next_JDN) + ".5 -> " +
                       str(next_delta_t) + ".\n")
    this_delta_t = prev_delta_t + (((the_JDN - prev_JDN) / JDN_range) *
                                        (next_delta_t - prev_delta_t))
    this_delta_t = this_delta_t + UT2_seasonal(the_JDN)
    
    if (do_trace > 0):
      tracefile.write ("the_JDN " + str(the_JDN) + ".5 -> " +
                       str(this_delta_t) + ".\n")
    return (this_delta_t)
      
  # Calculate the points of the parabola and place them in a dictionary.
  y_pos=dict()
  for this_JDN in range (start_date, end_date+1):
    y_pos[this_JDN] = ((a*(this_JDN**2))+(b*this_JDN)+c)

  # Add the UT2 correction to the parabola.
  for this_JDN in range (start_date, end_date+1):
      y_pos[this_JDN] = y_pos[this_JDN] + UT2_seasonal(this_JDN)

  # Find the date at which the astronomical projection intersets with
  # the projection from the IERS.
  intersection_delta = -1
  intersection_JDN = projection_end_JDN + 1
  source = "IERS UT1-UTC projection"
  this_delta_t_source = delta_t_all[source]
  
  for this_JDN in range (projection_start_JDN, projection_end_JDN):
    astro_delta_t = astro_interpolate(this_JDN)
    projection_delta_t = this_delta_t_source[this_JDN]
    if (intersection_delta < 0):
      intersection_JDN = this_JDN
      intersection_delta = abs(astro_delta_t - projection_delta_t)
    if (intersection_delta > abs(astro_delta_t - projection_delta_t)):
      intersection_JDN = this_JDN
      intersection_delta = abs(astro_delta_t - projection_delta_t)
  if (verbosity_level > 0):
    print ("Astro and IERS projection intersection at " +
           str(intersection_JDN) + " = " + greg(intersection_JDN, "-", 0) +
           ".")
    print ("intersection delta: " + str(intersection_delta) + ".")
  
  # The intersection between the astronomical projection and the IERS
  # projection
  # is used as an anchor for stretching the parabola.
  parabola_anchor_X = intersection_JDN
  parabola_anchor_Y = deltaT(parabola_anchor_X)
    
  parabola_offset = (parabola_anchor_Y - y_pos[parabola_anchor_X])
  if (verbosity_level > 0):
    print ("Parabola anchor X = " + str(parabola_anchor_X) +
           ", Y = " + str(parabola_anchor_Y) + ".")
    print ("Parabola offset: " + str(parabola_offset) + ".")

  # Calculate how to stretch the parabola so it touches the anchor point.
  parabola_max_found = 0
  parabola_min_found = 0
  parabola_anchor_found = 0
  for this_JDN in range (start_date, end_date+1):
    if (parabola_max_found == 0):
      parabola_max = y_pos[this_JDN]
      parabola_max_found = 1
    if (y_pos[this_JDN] > parabola_max):
      parabola_max = y_pos[this_JDN]
    if (parabola_min_found == 0):
      parabola_min = y_pos[this_JDN]
      parabola_X_at_Y_min = this_JDN
      parabola_min_found = 1
    if (y_pos[this_JDN] < parabola_min):
      parabola_min = y_pos[this_JDN]
      parabola_X_at_Y_min = this_JDN
    if (parabola_anchor_found == 0):
      parabola_X_anchor = this_JDN
      parabola_delta = abs(parabola_anchor_Y - y_pos[this_JDN])
      parabola_anchor_found = 1
    if ((abs(parabola_anchor_Y - y_pos[this_JDN])) < parabola_delta):
      parabola_X_anchor = this_JDN
      parabola_delta = abs(parabola_anchor_Y - y_pos[this_JDN])
  parabola_height = parabola_max - parabola_min
  parabola_width = end_date - start_date
  parabola_height_stretch = ((parabola_anchor_Y - parabola_height) /
                      (y_pos[parabola_anchor_X] - parabola_height))
  parabola_width_stretch = ((parabola_anchor_X - parabola_width) /
                      (parabola_anchor_X - parabola_width))
  if (verbosity_level > 0):
    print ("Parabola Y max: " + str(parabola_max) + ".")
    print ("Parabola at Y min: " + str(parabola_X_at_Y_min) + ": " +
           str(y_pos[parabola_X_at_Y_min]) + ".")
    print ("Parabola X min: " + str(start_date) + ".")
    print ("Parabola X max: " + str(end_date) + ".")
    print ("Parabola height: " + str(parabola_height) + ".")
    print ("Parabola width: " + str(parabola_width) + ".")
    print ("Parabola at X anchor: " + str(parabola_anchor_X) + ": " +
           str(y_pos[parabola_anchor_X]) + ".")
    print ("Parabola at Y anchor: " + str(parabola_X_anchor) + ": " +
           str(y_pos[parabola_X_anchor]) + ".")
    print ("Parabola delta: " + str(parabola_delta) + ".")
    print ("Parabola height stretch: " + str(parabola_height_stretch) + ".")
    print ("Parabola width stretch: " + str(parabola_width_stretch) + ".")

  # Perform the stretch
  for this_JDN in range (start_date, end_date+1):
    y_pos[this_JDN] = ((parabola_height_stretch *
                        (y_pos[this_JDN] - parabola_height))
                        + parabola_height)

  if (do_trace > 0):
    tracefile.write ("Parabola results:\n")
    tracefile.write (" Max: " + str(parabola_max) + ".\n")
    tracefile.write (" Min: " + str(parabola_min) +
                     " at " + str(parabola_X_at_Y_min) + ".\n")
    tracefile.write (" Height: " + str(parabola_height) + ".\n")
    tracefile.write (" Width: " + str(parabola_width) + ",\n")
    tracefile.write (" Offset: " + str(parabola_offset) + ".\n")
    tracefile.write (" Height stretch: " + str(parabola_height_stretch) +
                     ".\n")
    tracefile.write (" Width stretch: " + str(parabola_width_stretch) + ".\n")
    tracefile.write (" Anchor_X: " + str(parabola_anchor_X) + ".\n")
    tracefile.write (" delta: " + str(parabola_delta) + ".\n")
    tracefile.write (" Values:\n")
    pprint.pprint (y_pos, tracefile)
    
  # Place the computed values in the delta T dictionary.
  source = "Parabola"
  for this_JDN in y_pos:
    if (source not in delta_t_all):
      delta_t_all[source] = dict()
      source_list = source_list + [source]
    this_delta_t_source = delta_t_all[source]
    this_delta_t_source[this_JDN] = y_pos[this_JDN]

  # ade from the IERS projection to the astronomical projection
  # and then to the parabola.

  source_1 = "IERS UT1-UTC projection"
  source_2 = "Astronomical Projection"
  source_3 = "Parabola"

  # Dates for fading
  date_A = last_delta_T_from_IERS_date
  date_B = intersection_JDN
  date_C = end_date
    
  source_1_delta_t_dict = delta_t_all[source_1]
  source_2_delta_t_dict = delta_t_all[source_2]
  source_3_delta_t_dict = delta_t_all[source_3]

  fade_time_1 = date_B - date_A
  fade_time_2 = date_C - date_B
  if (verbosity_level > 0):
    print ("Fade in is from " + greg(date_A, "-", 0) + " to " +
           greg(date_B, "-", 0) + " to " + greg(date_C, "-", 0) + " :\n " +
           "  " + str(fade_time_1) + " and " + str(fade_time_2) + " days.")

  for this_JDN in range (date_A, date_B):
    the_fraction = (this_JDN - date_A) / fade_time_1
    if (the_fraction > 1.0):
      the_fraction = 1.0
    if ((the_fraction < 1.0) and (this_JDN in source_1_delta_t_dict)):
      delta_t_1 = source_1_delta_t_dict [this_JDN]
      delta_t_2 = astro_interpolate(this_JDN)
      new_delta_t = ((the_fraction * delta_t_2) +
                       ((1.0 - the_fraction) * delta_t_1))
    else:
      new_delta_t = astro_interpolate(this_JDN)
    if (the_fraction > 1.0):
      source = source_2
    else:
      source = source_1 + " + " + source_2
    delta_t [this_JDN] = new_delta_t
    delta_t_source[this_JDN] = source
    if (source not in delta_t_all):
      delta_t_all[source] = dict()
      source_list = source_list + [source]
    this_delta_t_source = delta_t_all[source]
    this_delta_t_source[this_JDN] = new_delta_t
    
  for this_JDN in range (date_B, end_date):
    the_fraction = (this_JDN - date_B) / fade_time_2
    if (the_fraction > 1.0):
      source = source_3
    else:
      source = source_2 + " + " + source_3
    if (the_fraction < 1.0):
      delta_t_2 = astro_interpolate(this_JDN)
      delta_t_3 = source_3_delta_t_dict [this_JDN]
      new_delta_t = ((the_fraction * delta_t_3) +
                         ((1.0 - the_fraction) * delta_t_2))
    else:
      new_delta_t = source_3_delta_t_dict [this_JDN]
    delta_t [this_JDN] = new_delta_t
    delta_t_source[this_JDN] = source
    if (source not in delta_t_all):
      delta_t_all[source] = dict()
      source_list = source_list + [source]
    this_delta_t_source = delta_t_all[source]
    this_delta_t_source[this_JDN] = new_delta_t
    
  rebuild_interpolations()
  #
  # Tell the trace file the resulting delta T and delta T source information.
  #
  if (do_trace == 1):
    tracefile.write ("After fade:\n")
    tracefile.write ("delta_t:\n")
    pprint.pprint (delta_t, tracefile)
    tracefile.write ("delta_t_source:\n")
    pprint.pprint (delta_t_source, tracefile)
    
min_year_int = int(min_year)
max_year_int = int(max_year + 0.5)

if (do_trace > 0):
  tracefile.flush()
  
if (verbosity_level > 0):
  print ("Start date is " + str(start_date) + ".5 = " +
         greg (start_date, " ", 0))
if (have_latex_start_jdn == 0):
  latex_start_jdn = int(start_date)
if (have_csv_start_jdn == 0):
  csv_start_jdn = int(start_date)
if (have_gnuplot_start_jdn == 0):
  gnuplot_start_jdn = int(start_date)
if (have_c_start_jdn == 0):
  c_start_jdn = int(start_date)
if (have_UT1UTC_start_jdn == 0):
  UT1UTC_start_jdn = int(start_date)
    
if (verbosity_level > 0):
  print ("End date is " + str(end_date) + ".5 = " + greg (end_date, " ", 0))
if (have_latex_end_jdn == 0):
  latex_end_jdn = int(end_date)
if (have_csv_end_jdn == 0):
  csv_end_jdn = int(end_date)
if (have_gnuplot_end_jdn == 0):
  gnuplot_end_jdn = int(end_date)
if (have_c_end_jdn == 0):
  c_end_jdn = int(end_date)
if (have_UT1UTC_end_jdn == 0):
  UT1UTC_end_jdn = int(end_date)

if (verbosity_level > 0):
  print ("Base for calculating DTAI is " + str(DTAI_base_date) +
         ".5 = " + greg(DTAI_base_date, "-", 0) + " with delta T " +
         str(DTAI_base_dt))

#
# Optionally, output the dates for which we have the value of Delta T
# as LaTeX source, suitable for making a table.
#
if ((do_latex_output == 1) & (error_counter == 0)):
  latex_output_file = open (latex_output_file_name, 'wt')
  latex_output_file.write ("\\begin{longtable}" +
                           "{|r|S[table-number-alignment=right," +
                           "table-figures-integer=5," +
                           "table-figures-decimal=4]|r|}" + "\n")
  latex_output_file.write ("\\caption{Values of $\\Delta$T ")
  latex_output_file.write ("from " + greg (latex_start_jdn, " ", 1) +
                           " to " +
                           greg (latex_end_jdn, " ", 1) + "} \\\\" + "\n")
  latex_output_file.write ("\\hline Date &" +
                           "{$\\Delta$T} &" +
                           " Julian Day \\endhead \\hline " + "\n")
  latex_output_file.write ("\\label{table:delta_t}" + "\n")
  
  for day_no in sorted(delta_t.keys()):
    if ((day_no >= latex_start_jdn) and (day_no <= latex_end_jdn)):
      delta_t_val = delta_t [day_no]
      latex_output_file.write (greg (day_no, " ", 1) + " & " +
                               str(round(delta_t_val,4)) + "& " +
                               "\\num{" + str(day_no) + ".5}" +
                               "\\\\\\hline" + "\n")
      
  latex_output_file.write ("\\end{longtable}" + "\n")
  latex_output_file.close()

#
# Optionally, output the dates for which we have a value of delta T
# as a CSV file.  Include all sources and sort by date.
#
delta_t_all_data = dict()
if ((do_csv_output == 1) & (error_counter == 0)):
  csv_output_file = open (csv_output_file_name, 'wt')
  csv_output_file.write ("JDN;Year;Month;Day;date;delta_t;source\n")
  for source in source_list:
    this_delta_t_source = delta_t_all[source]
    for this_JDN in this_delta_t_source:
      delta_t_val = this_delta_t_source [this_JDN]
      if (this_JDN not in delta_t_all_data):
        delta_t_all_data[this_JDN] = list()
      old_list = delta_t_all_data[this_JDN]
      delta_t_all_data[this_JDN] = old_list + [(source, delta_t_val)]
  for this_JDN in range (start_date, end_date+1):
    if (this_JDN in delta_t_all_data):
      data_list = delta_t_all_data[this_JDN]
      for data_item in data_list:
        (source, delta_t_val) = data_item
        (year_no, month_no, mday_no) = ymd_from_JDN (this_JDN)
        if ((this_JDN >= csv_start_jdn) and (this_JDN <= csv_end_jdn)):
          csv_output_file.write (str(this_JDN) + ";" + str(year_no) + ";" +
                                 str(month_no) + ";" + str(mday_no) + ";" +
                                 greg (this_JDN, " ", 2) + ";" +
                                 str(delta_t_val) + ";" + source + "\n")
  csv_output_file.close()

#
# Optionally, write a file that can be parsed and plotted
# using gnuplot.  The plot will show the change in delta T over time.
#
if ((do_gnuplot_output == 1) & (error_counter == 0)):
  gnuplot_output_file = open (gnuplot_output_file_name, 'wt')
  first_point_plotted = 0
  for day_no in sorted(delta_t.keys()):
    if ((day_no >= gnuplot_start_jdn) & (day_no <= gnuplot_end_jdn)):
      delta_t_val = delta_t [day_no]
      if (first_point_plotted == 0):
        if (day_no > gnuplot_start_jdn):
          gnuplot_output_file.write (str (gnuplot_start_jdn) + " " +
                                     str (delta_t_val) + "\n")
          first_point_plotted = 1
      gnuplot_output_file.write (str (day_no) + " " +
                                 str (delta_t_val) + "\n")

    gnuplot_output_file.write (str (gnuplot_end_jdn) + " " +
                               str (delta_t_val) + "\n")
    gnuplot_output_file.close()

#
# Convert the values of Delta T into a a series of steps
# to keep UTC within max_abs_delta_t seconds of the rotation of the Earth.
# The result is a dictionary of days with more or less than 86,400 seconds.
#
jdn_priority = dict()
last_day = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

# Subroutine to mark a high-priority date for an extraordinary day.
# A date's priority will not be lowered.
def mke (yearno, monthno, dayno, priority):
  # dayno == -1 means the last day of the month
  if (dayno == -1):
    if (monthno == 2):
      # worry about leap year
      if (is_leap (yearno)):
        dayno = 29          
      else:
        dayno = 28
    else:
      dayno = last_day [monthno-1]
  this_JDN = jdn (yearno, monthno, dayno)
  if (this_JDN not in jdn_priority):
    jdn_priority [this_JDN] = priority
    if (do_trace > 1):
      tracefile.write ("mke: JDN " + str(this_JDN) + " = " +
                       greg (this_JDN, "-", 0) + " = " +
                       str(yearno) + "-" + str(monthno) + "-" +
                       str(dayno) + " has priority " + str(priority) + ".\n")
  return

# Open the output file.
file_name = arguments ['output_file']
outfile = open (file_name, 'wt')

# Return the difference between TAI, which always counts SI seconds,
# and UT1, which measures the rotation of the Earth.
def deltaTAI (this_JDN):
  if (do_trace > 1):
    tracefile.write ("deltaTAI of " + greg(this_JDN, " ", 0) + ".\n")
    tracefile.flush ()
  if (this_JDN < jdn(-2000,1,1)):
      return (deltaTAI (jdn(-2000,1,1)))

  if (this_JDN > jdn(7000,1,1)):
    base_date = jdn(7000,1,1)
    base_deltaTAI = deltaTAI (base_date)
    increment = base_deltaTAI - deltaTAI (base_date - 1)
    numdays = this_JDN - base_date
    return_val = base_deltaTAI + (increment * numdays)
    if (do_trace > 0):
      tracefile.write ("base_date = " + str(base_date) +
                       ", base_deltaTAI = " + str(base_deltaTAI) +
                       ", increment = " + str(increment) +
                       ", numdays = " + str(numdays) +
                       ", return_val = " + str(return_val) + ".\n")
  else:
    return_val = deltaT (this_JDN) - DTAI_base_dt
    
  if (do_trace > 1):
    tracefile.write ("deltaTAI of " + greg(this_JDN, " ", 0) + " is " +
                     str(return_val) + ".\n")  
  return return_val

#
# For debugging, tell the trace file all the values of deltaTAI.
#
if (do_trace > 1):
  tracefile.write ("All values of deltaTAI:\n")
  for this_JDN in range(jdn(-2000,1,1), jdn(7000,1,2)):
    tracefile.write (" " + greg (this_JDN, " ", 0) + "=" +
                     str(deltaTAI(this_JDN)) + ".\n")
  
#
# As we go through the timeline, there will be some choice as to
# when we schedule an extraordinary day.  We use a priority system,
# as follows:
#
# priority 1 days are those designated by the IERS, starting in 1972.
# priority 2 days are those chosen by Tony Finch, from 1958 through 1971.
# priority 3 days are December 31 and June 30 of any year, except
#  those days with higher priority.
# priority 4 days are March 31 and September 30 of any year.
# priority 5 days are the last day of any month, except those days
#  with higher priority.
# priority 6 days are the 15th of any month.
# priority 7 days are all days without a higher priority.
#

# We record the priority 1-6 days in a dictionary; any day not in
# the dictionary is a priority 7.

#
# Priority 1 from the IERS,
# last updated July 7, 2016, to include December 31, 2016.
#
mke(1972,6,30,1)
mke(1972,12,31,1)
mke(1973,12,31,1)
mke(1974,12,31,1)
mke(1975,12,31,1)
mke(1976,12,31,1)
mke(1977,12,31,1)
mke(1978,12,31,1)
mke(1979,12,31,1)
mke(1981,6,30,1)
mke(1982,6,30,1)
mke(1983,6,30,1)
mke(1985,6,30,1)
mke(1987,12,31,1)
mke(1989,12,31,1)
mke(1990,12,31,1)
mke(1992,6,30,1)
mke(1993,6,30,1)
mke(1994,6,30,1)
mke(1995,12,31,1)
mke(1997,6,30,1)
mke(1998,12,31,1)
mke(2005,12,31,1)
mke(2008,12,31,1)
mke(2012,6,30,1)
mke(2015,6,30,1)
mke(2016,12,31,1)

#
# Priority 2 from Tony Finch
# DTAI was 0 on January 1, 1958, by definition,
# and 10 on January 1, 1972, so there were 10
# leap seconds between those dates.
#
mke(1959,6,30,2)

mke(1961,6,30,2)
mke(1963,6,30,2)
mke(1964,12,31,2)
mke(1966,6,30,2)
mke(1967,6,30,2)
mke(1968,6,30,2)
mke(1969,6,30,2)

mke(1970,6,30,2)
mke(1971,6,30,2)

#
# Priority 3: the last day of June and December in any year:
#
for yearno in range (min_year_int, max_year_int+1):
  mke (yearno, 6, -1, 3)
  mke (yearno, 12, -1, 3)

#
# Priority 4: the last day of March and September in any year:
#
for yearno in range (min_year_int, max_year_int+1):
  mke (yearno, 3, -1, 4)
  mke (yearno, 9, -1, 4)

#
# Priority 5: the last day of all other months:
#
for yearno in range (min_year_int, max_year_int+1):
  for monthno in range (1, 13):
    mke (yearno, monthno, -1, 5)

#
# Priority 6: the 15th of any month:
#
for yearno in range (min_year_int, max_year_int+1):
  for monthno in range (1, 13):
    mke (yearno, monthno, 15, 6)

if (do_trace == 1):
  tracefile.flush()

# Scan through the timeline identifying the extraordinary days.
jdn_edays = dict ()

#
# Subroutine to scan an interval of time, inserting leap seconds
# if necessary.  The return value is the start of the next interval
# to scan and the new base_dt.
#
def scan_interval (base_dt, start_jdn, limit_jdn, max_deviation):

  start_deltaT = deltaT(start_jdn)
  start_deviation = base_dt - start_deltaT
  if (abs(start_deviation) > max_deviation):
    if (do_trace == 1):
      tracefile.write ("Start_deviation too large!/n")
    print ("Start deviation too large!")
    print (" Base_dt = " + str(base_dt) +
           ", start_jdn = " + str(start_jdn) +
           ", its deltaT = " + str(start_deltaT) +
           ", its deviation = " + str(start_deviation) + ".")
  if (do_trace >= 1):
    tracefile.flush()
    tracefile.write ("\n" + "Scan_interval: base_dt " + str(base_dt) +
                     " start_jdn " + str(start_jdn) + ": " +
                     greg(start_jdn, " ", 0) +
                     " (" + str(deltaT(start_jdn)) + ")\n" +
                     " limit " + str(limit_jdn) + ": " +
                     greg(limit_jdn, " ", 0) +
                     " (" + str(deltaT(limit_jdn)) + ")\n" +
                     " initial deviation " + str(base_dt - deltaT(start_jdn)) +
                     " max deviation " + str(max_deviation) + ".\n")
    tracefile.flush()

  scan_direction = 1
  if (limit_jdn < start_jdn):
    scan_direction = -1

  best_jdn = None
  for this_JDN in range (start_jdn, limit_jdn + scan_direction,
                         scan_direction):
    deviation = base_dt - deltaT(this_JDN)
    if ((abs(deviation) >= (0.7 * max_deviation)) and (best_jdn != None)):
      # We need to leap.
      leap_direction = 1
      if (deviation > 0):
        leap_direction = -1
      # Do a leap of max_deviation at the best place we've found.
      if (best_jdn not in jdn_edays):
        jdn_edays[best_jdn] = 86400
      jdn_edays[best_jdn] = (jdn_edays[best_jdn] +
                             (leap_direction * scan_direction * max_deviation))
      new_base_dt = base_dt + (leap_direction * max_deviation)
      if (do_trace >= 1):
        old_deviation = base_dt - deltaT(best_jdn)
        new_deviation = new_base_dt - deltaT(best_jdn)
        best_priority = jdn_priority.get(best_jdn, 7)
        tracefile.write ("Make leap:" +
                         " caused by jdn " + str(this_JDN) +
                         " with deltaT " + str(deltaT(this_JDN)) + "\n" +
                         " meaning deviation of " + str(deviation) + ".\n" +
                         " Leap at jdn " + str(best_jdn) +
                         " (" + greg(best_jdn, " ", 0) + ") \n" +
                         " with deltaT " + str(deltaT(best_jdn)) +
                         " and priority " + str(best_priority) + ".\n" +
                         " New lod is " + str(jdn_edays[best_jdn]) + "\n" +
                         " old deviation " + str(old_deviation) +
                         " new deviation " + str(new_deviation) + "\n" +
                         " old base_dt " + str(base_dt) +
                         " new base_dt " + str(new_base_dt) + ".\n")
      # Continue the scan from the day after the leap.
      # The next leap may need to be on a day with lower priority.
      return (best_jdn + scan_direction, new_base_dt)

    if (do_trace == 1):
      tracefile.write ("Possible leap: JDN " + str(this_JDN) +
                       " deltaT " + str(deltaT(this_JDN)) + "\n" +
                       " deviation " + str(deviation) +
                       " priority " + str(jdn_priority.get(this_JDN, 7)) +
                       ".\n")         
    
    # See if we can leap here.
    if (abs(deviation) <= (0.15 * max_deviation)):
      # Do not consider any times before this one when choosing
      # which day is to contain the leap second.
      best_jdn = None
      if (do_trace == 1):
        tracefile.write (" cannot leap here because abs(deviation) <= " +
                         str(0.15 * max_deviation) + ".\n")
      continue
    
    if (abs(deviation) <= (0.3 * max_deviation)):
      # Do not leap when we are close to zero lest we get too close
      # to max_deviation
      if (do_trace == 1):
        tracefile.write (" cannot leap here because abs(deviation) <= " +
                         str(0.3 * max_deviation) + ".\n")
      continue
                         
    # This is a reasonable place to leap.
    if (best_jdn == None):
      best_jdn = this_JDN
      if (do_trace == 1):
        tracefile.write (" First fesaible JDN since being close to 0.\n")
      continue
    
    best_priority = jdn_priority.get(best_jdn, 7)
    this_priority = jdn_priority.get(this_JDN, 7)
    if (this_priority <= best_priority):
      best_jdn = this_JDN
      if (do_trace >= 1):
        tracefile.write (" better jdn: " + str(best_jdn) +
                         " with priority " + str(this_priority) + ".\n")
    else:
      if (do_trace == 1):
        tracefile.write (" not a better JDN.\n")
  
  # We have completed the scan.
  if (do_trace >= 1):
    tracefile.write ("Reached scan limit.  jdn is " +
                     str(limit_jdn + scan_direction) + ", base_dt is " +
                     str(base_dt) + ".\n")
  return (limit_jdn + scan_direction, base_dt)
  
#
# Scan through the timeline, generating leaps as needed.
# We first scan forward from January 1, 1958, to the end date,
# then scan backward from January 1, 1958, to the start date.

if (have_max_abs_delta_t):
  if (do_trace == 1):
    tracefile.write ("Starting futureward scan.\n")

  scan_jdn = jdn(1958,1,1)
  end_scan_jdn = end_date
  base_dt = deltaT(scan_jdn)
  while (scan_jdn < end_scan_jdn):
    (scan_jdn, base_dt) = scan_interval (base_dt, scan_jdn, end_scan_jdn,
                                         max_abs_delta_t)
  if (do_trace == 1):
    tracefile.write ("Starting pastward scan.\n")
  
  scan_jdn = jdn(1958,1,1)
  end_scan_jdn = start_date
  base_dt = deltaT(scan_jdn)
  while (scan_jdn > end_scan_jdn):
    (scan_jdn, base_dt) = scan_interval (base_dt, scan_jdn, end_scan_jdn,
                                         max_abs_delta_t)
else:

  # Max abs delta T until 2026 is 1; starting in 2027 it is 3600.
  
  if (do_trace == 1):
    tracefile.write ("Starting futureward scan to 2026.\n")

  scan_jdn = jdn(1958,1,1)
  end_scan_jdn = jdn(2026,12,31)
  base_dt = deltaT(scan_jdn)
  while (scan_jdn < end_scan_jdn):
    (scan_jdn, base_dt) = scan_interval (base_dt, scan_jdn, end_scan_jdn, 1)

  if (do_trace == 1):
    tracefile.write ("Continuing futureward scan from 2026.\n")

  end_scan_jdn = end_date
  while (scan_jdn < end_scan_jdn):
    (scan_jdn, base_dt) = scan_interval (base_dt, scan_jdn, end_scan_jdn, 3600)

  if (do_trace == 1):
    tracefile.write ("Starting pastward scan.\n")
  
  scan_jdn = jdn(1958,1,1)
  base_dt = deltaT(scan_jdn)
  while (scan_jdn > start_date):
    (scan_jdn, base_dt) = scan_interval (base_dt, scan_jdn, start_date, 1)

#
# If requested, replace the extraordinary days from January 1, 1958
# to December 28, 2017 with those from Tony Finch and the IERS.
# They all have 86,401 seconds.
#
if (do_Tony_Finch_leaps):
  if (do_trace == 1):
    tracefile.write ("Tony Finch leaps:\n")
  for clear_jdn in range (jdn(1958,1,1), jdn(1972,1,1)):
    if clear_jdn in jdn_edays:
      if (do_trace == 1):
        tracefile.write (" delete leap at " + greg(clear_jdn, " ", 0) +
                         ".\n")
      del jdn_edays [clear_jdn]

  for fill_jdn in range (jdn(1958,1,1), jdn(1972,1,1)):
    if fill_jdn in jdn_priority:
      if (jdn_priority [fill_jdn] < 3):
        if (do_trace == 1):
          tracefile.write (" add leap at " + greg(fill_jdn, " ", 0) +
                         ".\n")
        jdn_edays [fill_jdn] = 86401

#
# If requested, replace the extraordinary days from January 1, 1973
# through December 31, 2026 with the official days from the IERS.
#
if (do_IERS_leaps):
  if (do_trace == 1):
    tracefile.write ("IERS leaps:\n")
  for clear_jdn in range (jdn(1972,1,1), jdn(2027,1,1)):
    if clear_jdn in jdn_edays:
      if (do_trace == 1):
        tracefile.write (" delete leap at " + greg(clear_jdn, " ", 0) +
                         ".\n")
      del jdn_edays [clear_jdn]

  for fill_jdn in range (jdn(1972,1,1), jdn(2027,1,1)):
    if fill_jdn in jdn_priority:
      if (jdn_priority [fill_jdn] < 3):
        if (do_trace == 1):
          tracefile.write (" add leap at " + greg(fill_jdn, " ", 0) +
                         ".\n")
        jdn_edays [fill_jdn] = 86401
  
#
# Show the resulting list of extraordinary days to the trace file.
#
if (do_trace == 1):
  tracefile.write ("Extraordinary days:\n")
  pprint.pprint (jdn_edays, tracefile)
  
# Compute DTAI, based on DTAI = 0 on January 1, 1958, at UTC 00:00.
dtai_dict = {}

dtai0_jdn_tuple = gcal2jd (1957,12,31)
dtai0_jdn = int(dtai0_jdn_tuple [0] + dtai0_jdn_tuple [1] + 0.5)
oldest_jdn = dtai0_jdn
latest_jdn = dtai0_jdn

if (do_trace == 1):
  tracefile.write ("Computing extraordinary days, dtai0_jdn = " +
                   str(dtai0_jdn) + ".5 = " + greg(dtai0_jdn, "-", 0) + ".\n")
dtai_dict [dtai0_jdn] = 0

# Walk futureward from January 1, 1958.
current_dtai = 0
jdn_list = sorted(jdn_edays.keys())
for this_JDN in jdn_list:
  if (this_JDN < oldest_jdn):
    oldest_jdn = this_JDN
  if (this_JDN > latest_jdn):
    latest_jdn = this_JDN
  if (this_JDN > dtai0_jdn):
    lod = jdn_edays [this_JDN]
    current_dtai = current_dtai + lod - 86400
    dtai_dict [this_JDN] = current_dtai

    if (do_trace == 1):
      tracefile.write ("Future eday of " + str(current_dtai) + ": " +
                   str(this_JDN) + " = " + greg(this_JDN, "-", 0) + ".\n")

# Walk pastward from January 1, 1958.
jdn_list = sorted(jdn_edays.keys(), reverse=1)
current_dtai = 0
for this_JDN in jdn_list:
  if (this_JDN < dtai0_jdn):
    dtai_dict [this_JDN] = current_dtai
    lod = jdn_edays [this_JDN]
    current_dtai = dtai_dict [this_JDN] - lod + 86400
    
    if (do_trace == 1):
      tracefile.write ("Past eday of " + str(current_dtai) + ": " +
                   str(this_JDN) + " = " + greg(this_JDN, "-", 0) + ".\n")

#dtai_dict [oldest_jdn] = current_dtai - 1

# Output the resulting table
for this_JDN in sorted(jdn_edays.keys()):
  lod = jdn_edays [this_JDN]
  dtai = dtai_dict [this_JDN]
  outfile.write (str(this_JDN) + "\t" + str(lod) + "\t" + str(dtai) + "\t" +
                 "# " + greg (this_JDN, " ", 0) + "\n")

outfile.close()

# Optionally, write a table of UT1-UTC.
if (do_UT1UTC_output):
  base_deltaT = deltaT (dtai0_jdn)
  if (do_trace == 1):
    tracefile.write ("Producing UT1-UTC, base_deltaT = " +
                     str(base_deltaT) + ".\n")
    pprint.pprint (delta_t_source, tracefile)
    
  leap = base_deltaT
  UT1UTC_dict = dict()
  prevous_source = "unknown"
  
  # Walk futureward from January 1, 1958, when UT1-UTC was 0.
  for this_JDN in range (dtai0_jdn, end_date):
    this_deltaT = deltaT (this_JDN)
    this_priority = jdn_priority.get(this_JDN, 7)
    UT1UTC = leap - this_deltaT
    lod = 86400
    if (this_JDN in jdn_edays):
      lod = jdn_edays[this_JDN]
    next_leap = leap + lod - 86400
    ymdf = jd2gcal (float(this_JDN), 0.5)
    year_no = ymdf [0]
    month_no = ymdf [1]
    mday_no = ymdf [2]
    if (this_JDN in delta_t_source):
      source = delta_t_source [this_JDN]
    else:
      source = previous_source
    UT1UTC_dict [this_JDN] = (year_no, month_no, mday_no, source, leap,
                              UT1UTC, this_priority)
    if (do_trace == 1):
      tracefile.write (" JDN " + str(this_JDN) +
                       " Year " + str(year_no) +
                       " Month " + str(month_no) +
                       " Day of month " + str(mday_no) +
                       " deltaT " + str(this_deltaT) +
                       " leap " + str(leap) +
                       " next_leap " + str(next_leap) +
                       " UT1-UTC " + str(UT1UTC) +
                       " priority " + str(this_priority) + 
                       " source " + source + ".\n")
    previous_source = source
    leap = next_leap
      
  # Walk pastward from January 1, 1958.
  leap = base_deltaT
  previous_source = "unknown"
  for this_JDN in range(dtai0_jdn, start_date-1, -1):
    this_deltaT = deltaT (this_JDN)
    this_priority = jdn_priority.get(this_JDN, 7)
    UT1UTC = leap - this_deltaT
    lod = 86400
    if (this_JDN in jdn_edays):
      lod = jdn_edays[this_JDN]
    next_leap = leap - lod + 86400
    ymdf = jd2gcal (float(this_JDN), 0.5)
    year_no = ymdf [0]
    month_no = ymdf [1]
    mday_no = ymdf [2]
    if (this_JDN in delta_t_source):
      source = delta_t_source [this_JDN]
    else:
      source = previous_source
    UT1UTC_dict [this_JDN] = (year_no, month_no, mday_no, source, leap,
                              UT1UTC, this_priority)

    if (do_trace == 1):
      tracefile.write (" JDN " + str(this_JDN) +
                       " Year " + str(year_no) +
                       " Month " + str(month_no) +
                       " Day of month " + str(mday_no) +
                       " deltaT " + str(this_deltaT) +
                       " leap " + str(leap) +
                       " next_leap " + str(next_leap) +
                       " UT1-UTC " + str(UT1UTC) +
                       " priority " + str(this_priority) + 
                       " source " + source + ".\n")
    previous_source = source
    leap = next_leap

  # Now that the data is collected, output it.
  UT1UTCfile = open (UT1UTC_output_file_name, "wt")
  UT1UTCfile.write ("JDN;Year;Month;Day;source;leap;UT1-UTC;priority\n")

  for this_JDN in range (UT1UTC_start_jdn, UT1UTC_end_jdn):
    (year_no, month_no, mday_no, source, leap, UT1UTC, this_priority) = (
      UT1UTC_dict[this_JDN])
    UT1UTCfile.write (str(this_JDN) + ";" +
                      str(year_no) + ";" +
                      str(month_no) + ";" +
                      str(mday_no) + ";" +
                      str(source) + ";" +
                      str(int(round(leap - base_deltaT))) + ";" +
                      format(UT1UTC, '.7f') + ";" +
                      str(this_priority) + "\n")
  
  UT1UTCfile.close()

if (do_trace > 0):
  tracefile.close()

if (error_counter > 0):
  print ("Encountered " + str(error_counter) + " errors.")

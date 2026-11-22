#!/usr/bin/python3
# -*- coding: utf-8
#
# Find the next leap second in the UT1-UTC.csv file.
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

import datetime
import csv
import calendar

from jdcal import gcal2jd, jd2gcal
import pprint

import argparse

parser = argparse.ArgumentParser (
  formatter_class=argparse.RawDescriptionHelpFormatter,
  description='Find the next leap second.',
  epilog='Copyright © 2026 by John Sauter' + '\n' +
  'License GPL3+: GNU GPL version 3 or later; ' + '\n' +
  'see <http://gnu.org/licenses/gpl.html> for the full text ' +
  'of the license.' + '\n' +
  'This is free software: you are free to change and redistribute it. ' +
  '\n' +
  'There is NO WARRANTY, to the extent permitted by law. ' + '\n' + '\n' +
  'The input file is the CSV file with UT1-UTC.' + '\n')
parser.add_argument ('input1_file',
                     help='The values of UT1-UTC in CSV format')
parser.add_argument ('--version', action='version', 
                     version='find_next_leap_second 2.1 2026-11-17',
                     help='print the version number and exit')
parser.add_argument ('--trace', metavar='trace_file',
                     help='write trace output to the specified file')
parser.add_argument ('--verbose', type=int, metavar='verbosity_level',
                     help='control the amount of output from the program: ' +
                     '1 is normal, 0 suppresses summary messages')

do_trace = 0
tracefile = ""
verbosity_level = 1
error_counter = 0

# Parse the command line.
arguments = parser.parse_args ()
arguments = vars(arguments)

if (arguments ['trace'] != None):
  do_trace = 1
  trace_file_name = arguments ['trace']
  tracefile = open (trace_file_name, 'wt')

# Subroutine to convert a Julian Day Number to its equivalent Gregorian date.
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul",
               "Aug", "Sep", "Oct", "Nov", "Dec"] 
def greg (JDN, separator):
  ymdf = jd2gcal (float(JDN), 0.5)
  year_no = ymdf [0]
  month_no = ymdf [1]
  day_no = ymdf [2]
  month_name = month_names [month_no-1]
  return (str(day_no) + separator + month_name + separator + str(year_no))

# Subroutine to convert a Gregorian date to its equivalnet Julian day number.
def Julian (the_year, the_month, the_day):
  float_1, float_2 = gcal2jd (the_year, the_month, the_day)
  Julian_day_number = int(float_1 + float_2 - 0.5)
  return (Julian_day_number)

# Parse a date into a Python date object.
def dateparse (y, m, d):
  the_date = datetime.date (y, m, d)
  return the_date

# Convert a Julian Day Number into a Python date object..
def JDN_to_date (the_JDN):
  ymdf = jd2gcal (float(the_JDN), 0.5)
  year_no = ymdf [0]
  month_no = ymdf [1]
  mday_no = ymdf [2]
  return (dateparse(year_no, month_no, mday_no))

# Compute today's date as a Julian day number.
today = datetime.date.today()
JDN_today = Julian (today.year, today.month, today.day)

# Read the CSV file.
input1_file_name = arguments["input1_file"]
with open (input1_file_name, newline='') as csvfile:
  the_reader = csv.DictReader(csvfile, delimiter=';')
  last_leap = None
  for csv_row in the_reader:
    this_leap = int(csv_row["leap"])
    if (last_leap == None):
      last_leap = this_leap
    if ((int(csv_row["JDN"]) > JDN_today) and (this_leap != last_leap)):
      next_leap_date = JDN_to_date (int(csv_row["JDN"])-1)
      leap_amount = this_leap - last_leap
      leap_amount_str = str(leap_amount)
      
      if (abs(leap_amount) < 1):
        leap_quantity = leap_amount_str + " second"
      else:
        leap_quantity = leap_amount_str + " seconds"
        
      print ("The next leap will be of " + leap_quantity +
             " on " + next_leap_date.strftime ("%B %d, %Y") + ".")
      break
    last_leap = this_leap
 
if (do_trace == 1):
  tracefile.close()

if (error_counter > 0):
  print ("Encountered " + str(error_counter) + " errors.")

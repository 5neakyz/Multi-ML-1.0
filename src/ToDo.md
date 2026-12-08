# changes i want to make

# logs
have a log handler file
check size of logs if over limit - clear them to prevent mas build up
set limit to 30,000 KB

## tracker logs

as the display logs update every second, do not record every update, only record when values change
ensuring to check if imei is already in list or not

record as csv
date time: 
coloumns: 
Imei
iccid
firmware - record file name / N/A if none or not pushed
personality - record file name / N/A if none or not pushed
server_ip
server_conn
GPRS
GPS


### example of tracker screen:

                       Production Test Screen
 
 
        IMEI            :865326063274081
 
        FW Version      :  25.2.2.1             crc 0xbcc1, size 837688 bytes
        SRVR            :172.17.168.157         Connected       5432
 
 
 
        Date and Time   08/12/26,16:28:33       Charge State    Managed Discharge
        GPRS            Connected               ICCID           89314404001400982079
        GPS Fix         TRUE FC 5 H
        GPS Antenna     0


## stager logs
enabling logging for the program, and open the log file and watch it
again, with it being handled to the size never gets to large

# colour codeing prod screen

if the device is on the prod screen add colourd highlight to select elements
check fw vers - get from firmware file name
check server ip - get from personality file
check server connection / Not Connected
check gprs connection / trying / disabled
check gps True / False


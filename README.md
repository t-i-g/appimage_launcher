Appimages on Chromebooks are a bit of a pain so I (ahem with admittidly AI assist) have come up with a quick and simple launcher to make life easier.
Once set up all you have to do is drop your AppImages in ~/appimages/ and when you run the launcher it should give you a nice menu and double clicking on the name or selecting it and clicking the launch button will fire it up for you and close the launcher.  It is designed so you pin it to your shelf.  

This is an ongoing arguement between man,  machine and the world of appimages.
```
sudo apt update
sudo apt install python3-tk python3-pil
mkdir -p ~/appimages
mkdir -p ~/.local/share/icons
mkdir -p ~/.local/share/applications
curl -L -o ~/.local/share/icons/launcher-icon.png https://cdn-icons-png.flaticon.com/128/1042/1042331.png
```
In Linux using your favourite editor (so vim obviously) edit 
```
vim -N ~/.local/share/applications/appimage-launcher.desktop
```
and make it read like this, substituting your username and paths in the obvious places if you want to put the script in /usr/local/bin for example but remember you might have to sudo for the that for permission reasons:
```
[Desktop Entry]
Version=1.0
Name=AppImage Manager
Comment=Manage and Launch AppImages
Exec=/usr/bin/python3 /home/YOUR_USERNAME/path/to/your/app_launcher.py
Icon=/home/YOUR_USERNAME/.local/share/icons/launcher-icon.png
Terminal=false
Type=Application
Categories=Utility;
StartupWMClass=appimage-launcher
```
You might need to reboot or wait for a while for the icon to show up in the launcher,  when it does then right click on it then pin to the shelf

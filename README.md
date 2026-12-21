# CKUI Wiki Folder
## Version 1.003
### Author: Arnaud Cassone © Artcraft Visuals

<img width="320" height="133" alt="CKUI official logo - Artcraft Visuals branding for the TouchDesigner-based UI framework and project management system" src="https://github.com/user-attachments/assets/b3413eec-c39a-4d50-a23b-e77bf7ff7962" />

## CKUI Support Assistant

This repository provides an AI-powered support assistant specifically designed to help with CKUI troubleshooting and configuration. The assistant is trained on the complete CKUI documentation and can provide instant help with:

### Assistant Capabilities

- **Module Configuration**: Get help setting up CKUI modules including Audio, Content Manager, Sensors, and more
- **Troubleshooting**: Resolve issues with Kinect Azure, Leap Motion, Lidar sensors, and other hardware integrations
- **Project Management**: Assistance with CKUI Project Manager setup and configuration
- **System Integration**: Help with rendering pipelines, stereo engines, and output configurations

### How to Use

1. Open the CKUI Support Assistant web interface : [CKUI Support Assistant](https://craftkontrol.github.io/CKUI/)
2. Enter your Mistral AI API key (get one from [Mistral AI Console](https://console.mistral.ai/))
3. Ask questions about any CKUI module or troubleshooting issue
4. Receive detailed, step-by-step guidance with relevant wiki links

The assistant provides accurate answers based exclusively on the official CKUI documentation and includes direct links to relevant wiki sections for further reading.


## CKUI Project Manager

The Project Manager prepares a CKUI project when it starts:

- **Setup**: create `config.json`, the logs folder and the `.gitignore` file if they are missing
- **Libraries**: download the CKUI libraries on demand
- **Updates**: compare the modules of the project with the library, and update them if you accept
- **Python**: create a virtual environment and install packages
- **Logger**: write the logs of the project, on the computer and on CKServer
- **Performance**: run TouchDesigner in High process priority and switch Windows to the High performance power plan

## Documentation

- [Installation](https://github.com/CraftKontrol/CKUI/wiki/Installation): install a project in a venue, step by step
- [Create a scene](https://github.com/CraftKontrol/CKUI/wiki/Create-a-scene): make a new scene from the Template
- [All the modules](https://github.com/CraftKontrol/CKUI/wiki)



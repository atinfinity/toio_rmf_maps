cmake_minimum_required(VERSION 3.5)

project(toio_rmf_maps)

find_package(ament_cmake REQUIRED)

file(GLOB_RECURSE traffic_editor_paths "maps/*.building.yaml")

foreach(path ${traffic_editor_paths})

  # Get the map name from the building.yaml file name
  string(REGEX REPLACE "\\.[^.]*\.[^.]*$" "" no_extension_path ${path})
  string(REGEX MATCH "[^\/]+$" map_name ${no_extension_path})

  set(map_path ${path})
  set(output_dir ${CMAKE_CURRENT_BINARY_DIR}/maps/${map_name})

  # Generate the nav graphs (no gazebo world generation; simulation uses
  # the existing toio_gazebo worlds instead)
  set(output_nav_graphs_dir ${output_dir}/nav_graphs/)
  set(output_nav_graphs_phony ${output_nav_graphs_dir}/phony)
  add_custom_command(
    OUTPUT ${output_nav_graphs_phony}
    COMMAND ros2 run rmf_building_map_tools building_map_generator nav ${map_path} ${output_nav_graphs_dir}
    DEPENDS ${map_path}
  )

  add_custom_target(generate_${map_name}_nav_graphs ALL
    DEPENDS ${output_nav_graphs_phony}
  )

  install(
    DIRECTORY ${output_dir}
    DESTINATION share/${PROJECT_NAME}/maps
  )

endforeach()

# Install the building.yaml sources and floorplan images as well so that
# building_map_server can be pointed at the installed share directory
install(DIRECTORY maps/ DESTINATION share/${PROJECT_NAME}/maps)

if(BUILD_TESTING)
  find_package(ament_cmake_pytest REQUIRED)
  ament_add_pytest_test(test_alignment scripts/verify_alignment.py
    ENV TOIO_RMF_MAPS_BUILD_DIR=${CMAKE_CURRENT_BINARY_DIR}
    WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}
  )
endif()

ament_package()
